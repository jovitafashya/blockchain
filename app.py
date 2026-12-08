import os
import socket
from typing import Any, Dict

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from werkzeug.utils import secure_filename

from blockchain import IjazahBlockchain
from pdf_generator import compute_bytes_sha256, compute_file_sha256, generate_ijazah_pdf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CERT_DIR = os.path.join(BASE_DIR, "certificates")
os.makedirs(CERT_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = "ijazahchain-local-demo-secret-key"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # Maks 16 MB

bc = IjazahBlockchain(BASE_DIR, difficulty=3)


def seed_initial_data() -> None:
    """Mengisi 2 data contoh ijazah saat blockchain masih baru (hanya berisi Genesis Block)."""
    bc.reload_from_disk()
    if len(bc.chain) > 1:
        return

    samples = [
        {
            "nomor_ijazah": "IJZ-2026-001",
            "nim": "202210370311001",
            "nama": "Alya Putri Rahmawati",
            "fakultas": "Fakultas Teknik dan Informatika",
            "prodi": "Teknik Informatika",
            "ipk": "3.87",
            "tanggal_lulus": "2026-08-20",
        },
        {
            "nomor_ijazah": "IJZ-2026-002",
            "nim": "202210370311045",
            "nama": "Bagas Pratama Wijaya",
            "fakultas": "Fakultas Teknik dan Informatika",
            "prodi": "Sistem Informasi",
            "ipk": "3.74",
            "tanggal_lulus": "2026-08-20",
        },
    ]

    for item in samples:
        filename, file_hash = generate_ijazah_pdf(item, CERT_DIR)
        item["file_name"] = filename
        item["file_hash"] = file_hash
        bc.add_ijazah_block(item)


seed_initial_data()


@app.route("/")
def dashboard():
    validation = bc.validate_chain()
    ijazah_blocks = [b.to_dict() for b in bc.chain if b.data.get("type") == "IJAZAH"]
    return render_template(
        "dashboard.html",
        validation=validation,
        ijazah_blocks=list(reversed(ijazah_blocks)),
        difficulty=bc.difficulty,
        public_key_preview=bc.get_public_key_pem(),
    )


@app.route("/terbitkan", methods=["GET", "POST"])
def terbitkan():
    created_block = None
    if request.method == "POST":
        nomor_ijazah = request.form.get("nomor_ijazah", "").strip()
        nim = request.form.get("nim", "").strip()
        nama = request.form.get("nama", "").strip()
        fakultas = request.form.get("fakultas", "").strip()
        prodi = request.form.get("prodi", "").strip()
        ipk = request.form.get("ipk", "").strip()
        tanggal_lulus = request.form.get("tanggal_lulus", "").strip()

        if not all([nomor_ijazah, nim, nama, fakultas, prodi, ipk, tanggal_lulus]):
            flash("Semua kolom data ijazah wajib diisi.", "error")
            return render_template("terbitkan.html", created_block=None)

        ijazah_data: Dict[str, Any] = {
            "nomor_ijazah": nomor_ijazah,
            "nim": nim,
            "nama": nama,
            "fakultas": fakultas,
            "prodi": prodi,
            "ipk": ipk,
            "tanggal_lulus": tanggal_lulus,
        }

        uploaded_file = request.files.get("dokumen_ijazah")
        if uploaded_file and uploaded_file.filename:
            clean_name = secure_filename(uploaded_file.filename)
            stored_name = f"{secure_filename(nomor_ijazah)}_{clean_name}"
            save_path = os.path.join(CERT_DIR, stored_name)
            uploaded_file.save(save_path)
            ijazah_data["file_name"] = stored_name
            ijazah_data["file_hash"] = compute_file_sha256(save_path)
        else:
            filename, file_hash = generate_ijazah_pdf(ijazah_data, CERT_DIR)
            ijazah_data["file_name"] = filename
            ijazah_data["file_hash"] = file_hash

        try:
            block = bc.add_ijazah_block(ijazah_data)
            created_block = block.to_dict()
            flash(f"Ijazah {nomor_ijazah} berhasil diterbitkan dan dicatat ke Blok #{block.index}.", "success")
        except ValueError as exc:
            flash(str(exc), "error")

    return render_template("terbitkan.html", created_block=created_block)


@app.route("/verifikasi", methods=["GET", "POST"])
def verifikasi():
    mode = request.args.get("mode", "nomor")
    query = request.args.get("q", "").strip()
    result = None
    searched = False
    uploaded_info = None

    if request.method == "POST":
        mode = request.form.get("mode", "nomor")
        if mode == "nomor":
            query = request.form.get("query", "").strip()
            searched = True
            if query:
                result = bc.find_by_nomor_or_nim(query)
        elif mode == "file":
            searched = True
            f = request.files.get("file_ijazah")
            if f and f.filename:
                file_bytes = f.read()
                file_hash = compute_bytes_sha256(file_bytes)
                uploaded_info = {
                    "filename": f.filename,
                    "size_kb": round(len(file_bytes) / 1024, 2),
                    "sha256": file_hash,
                }
                result = bc.find_by_file_hash(file_hash)
            else:
                flash("Silakan pilih file dokumen ijazah untuk diverifikasi.", "error")
                searched = False
    elif query:
        searched = True
        result = bc.find_by_nomor_or_nim(query)

    return render_template(
        "verifikasi.html",
        mode=mode,
        query=query,
        result=result,
        searched=searched,
        uploaded_info=uploaded_info,
    )


@app.route("/explorer")
def explorer():
    validation = bc.validate_chain()
    blocks_with_status = []
    for block, report in zip(bc.chain, validation["blocks"]):
        blocks_with_status.append({"block": block.to_dict(), "report": report})

    return render_template(
        "explorer.html",
        validation=validation,
        blocks_with_status=blocks_with_status,
        chain_file_path=bc.chain_file,
    )


@app.route("/certificate/<path:filename>")
def download_certificate(filename: str):
    return send_from_directory(CERT_DIR, filename, as_attachment=False)


@app.route("/api/validate", methods=["GET"])
def api_validate():
    return jsonify(bc.validate_chain())


@app.route("/api/chain", methods=["GET"])
def api_chain():
    bc.reload_from_disk()
    return jsonify([b.to_dict() for b in bc.chain])


@app.route("/api/tamper", methods=["POST"])
def api_tamper():
    payload = request.get_json(silent=True) or request.form
    try:
        block_index = int(payload.get("block_index", 0))
        field = str(payload.get("field", "")).strip()
        new_value = str(payload.get("new_value", "")).strip()
        if not new_value:
            return jsonify({"ok": False, "error": "Nilai baru tidak boleh kosong."}), 400
        res = bc.tamper_block(block_index, field, new_value)
        validation = bc.validate_chain()
        return jsonify({"ok": True, "tamper": res, "validation": validation})
    except (ValueError, TypeError) as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


@app.route("/api/restore", methods=["POST"])
def api_restore():
    ok = bc.restore_backup()
    if not ok:
        flash("File backup belum tersedia.", "error")
    else:
        flash("Rantai blockchain berhasil dipulihkan ke kondisi valid terakhir.", "success")
    if request.is_json:
        return jsonify({"ok": ok, "validation": bc.validate_chain()})
    return redirect(url_for("explorer"))


@app.route("/api/reset", methods=["POST"])
def api_reset():
    bc.reset_chain()
    seed_initial_data()
    flash("Blockchain direset ulang dan diisi dengan 2 data contoh ijazah yang valid.", "success")
    if request.is_json:
        return jsonify({"ok": True, "validation": bc.validate_chain()})
    return redirect(url_for("explorer"))


def find_available_port(host: str = "127.0.0.1") -> int:
    env_port = os.environ.get("PORT")
    candidates = [int(env_port)] if env_port else [8080, 8000, 5050, 8888, 5500, 5000]
    for port in candidates:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((host, port))
                return port
            except OSError:
                continue
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return sock.getsockname()[1]


if __name__ == "__main__":
    chosen_port = find_available_port("127.0.0.1")
    print(f"\n>>> Buka aplikasi di browser: http://127.0.0.1:{chosen_port}\n")
    app.run(host="127.0.0.1", port=chosen_port, debug=False)

import hashlib
import os
import re
from typing import Dict, Tuple

from PIL import Image, ImageDraw, ImageFont


def compute_file_sha256(file_path: str) -> str:
    """Menghitung hash SHA-256 dari isi sebuah file secara streaming."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_bytes_sha256(content: bytes) -> str:
    """Menghitung hash SHA-256 dari bytes file."""
    return hashlib.sha256(content).hexdigest()


def _load_font(size: int, bold: bool = False, serif: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    fonts_dir = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
    if serif:
        candidates.extend(
            [
                os.path.join(fonts_dir, "timesbd.ttf" if bold else "times.ttf"),
                os.path.join(fonts_dir, "georgiab.ttf" if bold else "georgia.ttf"),
            ]
        )
    candidates.extend(
        [
            os.path.join(fonts_dir, "arialbd.ttf" if bold else "arial.ttf"),
            os.path.join(fonts_dir, "calibrib.ttf" if bold else "calibri.ttf"),
            os.path.join(fonts_dir, "segoeui.ttf"),
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def safe_filename(nomor_ijazah: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", nomor_ijazah.strip())
    return cleaned or "ijazah"


def generate_ijazah_pdf(ijazah_data: Dict[str, str], output_dir: str) -> Tuple[str, str]:
    """
    Membuat file PDF Ijazah resmi menggunakan Pillow dan mengembalikan (nama_file, sha256_hash).
    """
    os.makedirs(output_dir, exist_ok=True)
    width, height = 1600, 1130
    img = Image.new("RGB", (width, height), "#FAF8F2")
    draw = ImageDraw.Draw(img)

    navy = "#13294B"
    gold = "#B8860B"
    slate = "#334155"
    muted = "#64748B"

    # Bingkai sertifikat tiga lapis
    draw.rectangle([32, 32, width - 32, height - 32], outline=navy, width=8)
    draw.rectangle([48, 48, width - 48, height - 48], outline=gold, width=3)
    draw.rectangle([58, 58, width - 58, height - 58], outline=navy, width=1)

    font_uni = _load_font(36, bold=True, serif=True)
    font_sub = _load_font(20, bold=False, serif=False)
    font_title = _load_font(56, bold=True, serif=True)
    font_label = _load_font(23, bold=False, serif=False)
    font_value = _load_font(24, bold=True, serif=False)
    font_name = _load_font(42, bold=True, serif=True)
    font_sign_role = _load_font(21, bold=False, serif=False)
    font_sign_name = _load_font(21, bold=True, serif=False)
    font_badge_title = _load_font(18, bold=True, serif=False)
    font_small = _load_font(18, bold=False, serif=False)

    def draw_centered_at(cx: float, y: int, text: str, font: ImageFont.ImageFont, fill: str) -> None:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((cx - tw / 2, y), text, font=font, fill=fill)

    def draw_centered(y: int, text: str, font: ImageFont.ImageFont, fill: str) -> None:
        draw_centered_at(width / 2, y, text, font, fill)

    # Header Universitas
    draw_centered(95, "UNIVERSITAS TEKNOLOGI NUSANTARA", font_uni, navy)
    draw_centered(145, "KEMENTERIAN PENDIDIKAN TINGGI, SAINS, DAN TEKNOLOGI", font_sub, muted)
    draw.line([(180, 186), (width - 180, 186)], fill=gold, width=3)

    # Judul Ijazah
    draw_centered(216, "I J A Z A H", font_title, navy)
    draw_centered(292, f"Nomor Ijazah: {ijazah_data['nomor_ijazah']}", font_value, gold)

    # Nama Lulusan
    draw_centered(356, "Dengan ini menyatakan bahwa:", font_label, slate)
    draw_centered(402, ijazah_data["nama"].upper(), font_name, navy)
    draw.line([(380, 462), (width - 380, 462)], fill=navy, width=2)

    # Rincian Akademik
    left_x = 280
    colon_x = 650
    val_x = 685
    rows = [
        ("Nomor Induk Mahasiswa (NIM)", ijazah_data["nim"]),
        ("Fakultas", ijazah_data["fakultas"]),
        ("Program Studi", ijazah_data["prodi"]),
        ("Indeks Prestasi Kumulatif", str(ijazah_data["ipk"])),
        ("Tanggal Kelulusan", ijazah_data["tanggal_lulus"]),
    ]

    cur_y = 504
    for label, val in rows:
        draw.text((left_x, cur_y), label, font=font_label, fill=slate)
        draw.text((colon_x, cur_y), ":", font=font_label, fill=slate)
        draw.text((val_x, cur_y), val, font=font_value, fill=navy)
        cur_y += 46

    draw_centered(
        770,
        "Telah menyelesaikan seluruh persyaratan akademik dan dinyatakan lulus dengan gelar Sarjana.",
        font_label,
        slate,
    )

    # Kolom Bawah: Dekan (kiri), Badge Blockchain (tengah), Rektor (kanan) — simetris tanpa tumpang tindih
    left_cx = 315
    right_cx = 1285

    draw_centered_at(left_cx, 855, "Dekan Fakultas,", font_sign_role, slate)
    draw.line([(165, 955), (465, 955)], fill=navy, width=1)
    draw_centered_at(left_cx, 970, "Prof. Dr. Hendra Wijaya, M.Kom.", font_sign_name, navy)

    draw.rectangle([575, 858, 1025, 1008], outline=gold, fill="#F3EFE0", width=2)
    draw.rectangle([583, 866, 1017, 1000], outline=navy, width=1)
    draw_centered(884, "DIAMANKAN DENGAN BLOCKCHAIN", font_badge_title, navy)
    draw_centered(920, "SHA-256 + ECDSA Digital Signature", font_small, slate)
    draw_centered(954, f"Terbit: {ijazah_data['tanggal_lulus']}", font_small, muted)

    draw_centered_at(right_cx, 855, "Rektor Universitas,", font_sign_role, slate)
    draw.line([(1135, 955), (1435, 955)], fill=navy, width=1)
    draw_centered_at(right_cx, 970, "Prof. Dr. Ratna Kusuma, Ph.D.", font_sign_name, navy)

    filename = f"Ijazah_{safe_filename(ijazah_data['nomor_ijazah'])}.pdf"
    full_path = os.path.join(output_dir, filename)
    img.save(full_path, "PDF", resolution=150.0)
    file_hash = compute_file_sha256(full_path)
    return filename, file_hash

import base64
import hashlib
import json
import os
import shutil
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


class Block:
    """Merepresentasikan satu blok di dalam rantai blockchain ijazah."""

    def __init__(
        self,
        index: int,
        timestamp: str,
        data: Dict[str, Any],
        previous_hash: str,
        nonce: int = 0,
        signature: str = "",
        block_hash: Optional[str] = None,
    ) -> None:
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.signature = signature
        self.hash = block_hash if block_hash is not None else self.calculate_hash()

    def payload_for_signing(self) -> bytes:
        """Menghasilkan byte deterministik dari data ijazah untuk tanda tangan digital ECDSA."""
        canonical = json.dumps(self.data, sort_keys=True, ensure_ascii=False)
        return canonical.encode("utf-8")

    def calculate_hash(self) -> str:
        """Menghitung hash SHA-256 dari seluruh atribut inti blok."""
        block_content = {
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "signature": self.signature,
        }
        encoded = json.dumps(block_content, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "signature": self.signature,
            "hash": self.hash,
        }

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "Block":
        return cls(
            index=raw["index"],
            timestamp=raw["timestamp"],
            data=raw["data"],
            previous_hash=raw["previous_hash"],
            nonce=raw.get("nonce", 0),
            signature=raw.get("signature", ""),
            block_hash=raw.get("hash"),
        )


class IjazahBlockchain:
    """Mesin blockchain khusus verifikasi ijazah dengan SHA-256, Proof of Work, dan ECDSA."""

    def __init__(self, base_dir: str, difficulty: int = 3) -> None:
        self.base_dir = base_dir
        self.difficulty = difficulty
        self.data_dir = os.path.join(base_dir, "data")
        self.keys_dir = os.path.join(base_dir, "keys")
        self.chain_file = os.path.join(self.data_dir, "blockchain_data.json")
        self.backup_file = os.path.join(self.data_dir, "blockchain_backup.json")
        self.private_key_file = os.path.join(self.keys_dir, "private_key.pem")
        self.public_key_file = os.path.join(self.keys_dir, "public_key.pem")

        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.keys_dir, exist_ok=True)

        self.private_key, self.public_key = self._load_or_create_keys()
        self.chain: List[Block] = []
        self._load_or_initialize_chain()

    def _load_or_create_keys(self) -> Tuple[ec.EllipticCurvePrivateKey, ec.EllipticCurvePublicKey]:
        """Memuat pasangan kunci ECDSA (SECP256R1) universitas atau membuatnya jika belum ada."""
        if os.path.exists(self.private_key_file) and os.path.exists(self.public_key_file):
            with open(self.private_key_file, "rb") as f:
                private_key = serialization.load_pem_private_key(f.read(), password=None)
            with open(self.public_key_file, "rb") as f:
                public_key = serialization.load_pem_public_key(f.read())
            return private_key, public_key

        private_key = ec.generate_private_key(ec.SECP256R1())
        public_key = private_key.public_key()

        with open(self.private_key_file, "wb") as f:
            f.write(
                private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption(),
                )
            )
        with open(self.public_key_file, "wb") as f:
            f.write(
                public_key.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo,
                )
            )
        return private_key, public_key

    def _sign_data(self, data: Dict[str, Any]) -> str:
        """Menandatangani payload data ijazah menggunakan Private Key ECDSA."""
        canonical = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
        sig_bytes = self.private_key.sign(canonical, ec.ECDSA(hashes.SHA256()))
        return base64.b64encode(sig_bytes).decode("ascii")

    def verify_signature(self, data: Dict[str, Any], signature_b64: str) -> bool:
        """Memverifikasi tanda tangan digital ECDSA menggunakan Public Key universitas."""
        if not signature_b64:
            return False
        try:
            canonical = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
            sig_bytes = base64.b64decode(signature_b64.encode("ascii"))
            self.public_key.verify(sig_bytes, canonical, ec.ECDSA(hashes.SHA256()))
            return True
        except (InvalidSignature, ValueError, TypeError):
            return False

    def _mine_block(self, block: Block) -> Block:
        """Menjalankan Proof of Work sederhana hingga hash blok diawali sejumlah angka nol."""
        target_prefix = "0" * self.difficulty
        block.nonce = 0
        block.hash = block.calculate_hash()
        while not block.hash.startswith(target_prefix):
            block.nonce += 1
            block.hash = block.calculate_hash()
        return block

    def _create_genesis_block(self) -> Block:
        """Membuat blok pertama (Blok #0) sebagai akar rantai blockchain."""
        genesis_data = {
            "type": "GENESIS",
            "system": "Sistem Verifikasi Keaslian Ijazah Digital Berbasis Blockchain",
            "institution": "Universitas Teknologi Nusantara",
            "message": "Genesis Block - Akar Integritas Rantai Ijazah",
        }
        signature = self._sign_data(genesis_data)
        genesis = Block(
            index=0,
            timestamp="2026-01-01 00:00:00",
            data=genesis_data,
            previous_hash="0" * 64,
            nonce=0,
            signature=signature,
        )
        return self._mine_block(genesis)

    def _load_or_initialize_chain(self) -> None:
        if os.path.exists(self.chain_file):
            self.reload_from_disk()
        else:
            self.chain = [self._create_genesis_block()]
            self.save_chain(update_backup=True)

    def reload_from_disk(self) -> None:
        """Memuat ulang rantai blok langsung dari file JSON (penting untuk deteksi edit manual)."""
        with open(self.chain_file, "r", encoding="utf-8") as f:
            raw_chain = json.load(f)
        self.chain = [Block.from_dict(item) for item in raw_chain]

    def save_chain(self, update_backup: bool = True) -> None:
        raw_chain = [b.to_dict() for b in self.chain]
        with open(self.chain_file, "w", encoding="utf-8") as f:
            json.dump(raw_chain, f, indent=2, ensure_ascii=False)
        if update_backup:
            shutil.copyfile(self.chain_file, self.backup_file)

    def add_ijazah_block(self, ijazah_data: Dict[str, Any]) -> Block:
        """Menambahkan blok ijazah baru yang ditandatangani ECDSA dan di-mining dengan PoW."""
        self.reload_from_disk()
        # Pastikan tidak ada nomor ijazah duplikat
        nomor = ijazah_data.get("nomor_ijazah", "").strip().lower()
        for blk in self.chain:
            if blk.data.get("type") == "IJAZAH":
                existing = blk.data.get("nomor_ijazah", "").strip().lower()
                if existing == nomor:
                    raise ValueError(f"Nomor ijazah '{ijazah_data['nomor_ijazah']}' sudah terdaftar di Blok #{blk.index}.")

        payload = {"type": "IJAZAH", **ijazah_data}
        signature = self._sign_data(payload)
        latest_block = self.chain[-1]

        new_block = Block(
            index=len(self.chain),
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            data=payload,
            previous_hash=latest_block.hash,
            nonce=0,
            signature=signature,
        )
        mined_block = self._mine_block(new_block)
        self.chain.append(mined_block)
        self.save_chain(update_backup=True)
        return mined_block

    def validate_chain(self) -> Dict[str, Any]:
        """
        Memvalidasi seluruh blok dalam rantai dengan 4 pemeriksaan keamanan:
        1. Kesesuaian indeks berurutan
        2. Integritas hash blok (hitung ulang SHA-256 vs hash tersimpan)
        3. Pemenuhan target Proof of Work (prefix 000...)
        4. Keterkaitan previous_hash dengan hash blok sebelumnya
        5. Keabsahan tanda tangan digital ECDSA
        """
        self.reload_from_disk()
        target_prefix = "0" * self.difficulty
        block_reports: List[Dict[str, Any]] = []
        corrupted_indices: List[int] = []

        for i, block in enumerate(self.chain):
            errors: List[str] = []
            recalculated_hash = block.calculate_hash()

            if block.index != i:
                errors.append(f"Urutan index tidak sesuai (seharusnya {i}, tercatat {block.index}).")

            if block.hash != recalculated_hash:
                errors.append(
                    "Hash blok tidak cocok dengan isi data! Data di dalam blok telah diubah secara ilegal."
                )

            if not block.hash.startswith(target_prefix):
                errors.append(
                    f"Syarat Proof of Work gagal (hash tidak diawali '{target_prefix}')."
                )

            if i == 0:
                if block.previous_hash != "0" * 64:
                    errors.append("Previous hash Genesis Block tidak valid.")
            else:
                prev_block = self.chain[i - 1]
                if block.previous_hash != prev_block.hash:
                    errors.append(
                        f"Rantai terputus! previous_hash Blok #{block.index} tidak sama dengan hash Blok #{prev_block.index}."
                    )

            sig_valid = self.verify_signature(block.data, block.signature)
            if not sig_valid:
                errors.append("Tanda tangan digital ECDSA tidak valid (data bukan asli / telah dimodifikasi).")

            is_block_valid = len(errors) == 0
            if not is_block_valid:
                corrupted_indices.append(block.index)

            block_reports.append(
                {
                    "index": block.index,
                    "valid": is_block_valid,
                    "stored_hash": block.hash,
                    "recalculated_hash": recalculated_hash,
                    "hash_match": block.hash == recalculated_hash,
                    "pow_valid": block.hash.startswith(target_prefix),
                    "link_valid": (block.previous_hash == "0" * 64)
                    if i == 0
                    else (block.previous_hash == self.chain[i - 1].hash),
                    "signature_valid": sig_valid,
                    "errors": errors,
                }
            )

        return {
            "is_valid": len(corrupted_indices) == 0,
            "total_blocks": len(self.chain),
            "corrupted_blocks": corrupted_indices,
            "difficulty": self.difficulty,
            "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "blocks": block_reports,
        }

    def find_by_nomor_or_nim(self, query: str) -> Optional[Dict[str, Any]]:
        """Mencari ijazah berdasarkan Nomor Ijazah atau NIM dan menyertakan status validasi bloknya."""
        validation = self.validate_chain()
        q = query.strip().lower()
        if not q:
            return None

        for idx, block in enumerate(self.chain):
            if block.data.get("type") != "IJAZAH":
                continue
            nomor = str(block.data.get("nomor_ijazah", "")).strip().lower()
            nim = str(block.data.get("nim", "")).strip().lower()
            if q == nomor or q == nim:
                return {
                    "block": block.to_dict(),
                    "block_validation": validation["blocks"][idx],
                    "chain_valid": validation["is_valid"],
                }
        return None

    def find_by_file_hash(self, file_hash: str) -> Optional[Dict[str, Any]]:
        """Mencocokkan hash SHA-256 dokumen yang diunggah terhadap hash file yang tercatat di blockchain."""
        validation = self.validate_chain()
        target = file_hash.strip().lower()
        for idx, block in enumerate(self.chain):
            if block.data.get("type") != "IJAZAH":
                continue
            recorded_hash = str(block.data.get("file_hash", "")).strip().lower()
            if recorded_hash and recorded_hash == target:
                return {
                    "block": block.to_dict(),
                    "block_validation": validation["blocks"][idx],
                    "chain_valid": validation["is_valid"],
                }
        return None

    def tamper_block(self, block_index: int, field: str, new_value: str) -> Dict[str, Any]:
        """
        Simulasi serangan manipulasi data (tampering):
        Mengubah field di dalam blok secara langsung di storage tanpa re-mining maupun tanda tangan sah.
        """
        self.reload_from_disk()
        if block_index <= 0 or block_index >= len(self.chain):
            raise ValueError("Pilih blok ijazah yang valid (Blok #1 ke atas).")

        allowed_fields = {"nama", "nim", "prodi", "fakultas", "ipk", "nomor_ijazah", "tanggal_lulus"}
        if field not in allowed_fields:
            raise ValueError(f"Field '{field}' tidak dapat diubah pada simulasi.")

        target_block = self.chain[block_index]
        old_value = target_block.data.get(field, "")
        target_block.data[field] = new_value

        # Sengaja tidak menghitung ulang hash atau signature agar terdeteksi oleh validasi!
        self.save_chain(update_backup=False)
        return {
            "block_index": block_index,
            "field": field,
            "old_value": old_value,
            "new_value": new_value,
        }

    def restore_backup(self) -> bool:
        """Mengembalikan file blockchain ke kondisi snapshot valid terakhir sebelum simulasi tamper."""
        if not os.path.exists(self.backup_file):
            return False
        shutil.copyfile(self.backup_file, self.chain_file)
        self.reload_from_disk()
        return True

    def reset_chain(self) -> None:
        """Mereset seluruh blockchain kembali ke Genesis Block."""
        self.chain = [self._create_genesis_block()]
        self.save_chain(update_backup=True)

    def get_public_key_pem(self) -> str:
        with open(self.public_key_file, "r", encoding="utf-8") as f:
            return f.read()

# ====================================================================
# Bagian 1: Impor Library dan Inisialisasi Aplikasi
# ====================================================================
import os
import io
import re
import string
import shutil
import subprocess
import joblib
import nltk
from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
from nltk.corpus import stopwords
import datetime

# Inisialisasi aplikasi Flask dengan dukungan CORS (Cross-Origin Resource Sharing)
app = Flask(__name__)
CORS(app)


# ====================================================================
# Bagian 2: Pemuatan Model dan Data Pendukung
# ====================================================================
# Mendefinisikan path untuk model dan file leksikon slang
MODEL_PATH = 'sentiment_model.pkl'
SLANG_LEXICON_PATH = 'colloquial-indonesian-lexicon.csv'

# Blok try-except untuk memuat model dan data saat aplikasi dimulai
try:
    # Memuat model sentimen yang sudah dilatih
    model_sentiment = joblib.load(MODEL_PATH)
    # Memuat daftar stopwords Bahasa Indonesia dari NLTK
    try:
        stopwords_indonesian = set(stopwords.words('indonesian'))
    except LookupError: # Jika stopwords belum diunduh, unduh terlebih dahulu
        nltk.download('stopwords')
        stopwords_indonesian = set(stopwords.words('indonesian'))
    # Membaca file CSV berisi leksikon slang dan mengubahnya menjadi kamus
    df_slang = pd.read_csv(SLANG_LEXICON_PATH)
    normalization_dict = dict(zip(df_slang['slang'].astype(str), df_slang['formal'].astype(str)))
    print("✅ Model dan sumber daya pendukung berhasil dimuat!", flush=True)
except Exception as e:
    # Menangani error jika gagal memuat model atau file pendukung
    print(f"❌ Error saat memuat sumber daya awal: {e}", flush=True)
    model_sentiment = None
    normalization_dict = {}
    stopwords_indonesian = set()


# ====================================================================
# Bagian 3: Fungsi-fungsi Pra-pemrosesan Teks dan Deteksi Aspek
# ====================================================================
# Fungsi untuk mengganti kata-kata slang dengan kata formal berdasarkan kamus
def normalize_text(text):
    text = str(text)
    for word, replacement in normalization_dict.items():
        text = re.sub(r'\b' + re.escape(word) + r'\b', replacement, text, flags=re.IGNORECASE)
    return text

# Fungsi untuk membersihkan teks dari karakter yang tidak perlu
def clean_text(text):
    text = str(text).lower() # Ubah ke huruf kecil
    text = re.sub(r'@[A-Za-z0-9_]+', '', text) # Hapus mention
    text = re.sub(r'https?://\S+|www\.\S+', '', text) # Hapus URL
    text = re.sub(r'\\n', ' ', text) # Ganti newline dengan spasi
    text = re.sub(r'\d+', '', text) # Hapus angka
    text = text.translate(str.maketrans('', '', string.punctuation)) # Hapus tanda baca
    text = normalize_text(text) # Normalisasi kata slang
    tokens = text.split() # Pecah menjadi token (kata)
    tokens = [word for word in tokens if word not in stopwords_indonesian] # Hapus stopwords
    return ' '.join(tokens) # Gabungkan kembali menjadi teks

# Daftar kata kunci untuk mendeteksi aspek 'Pelayanan'
pelayanan_keywords = [
    'bantuan', 'bantu', 'dukungan', 'support', 'tanggapan', 'feedback', 'respons cepat', 'slow response', 'respon pelanggan', 'komunikasi', 'interaksi', 'balasan', 'jawaban',
    'pelayanan pelanggan', 'layanan pelanggan', 'customer service', 'cs', 'teknisi', 'teknikal support', 'teknis', 'call center', 'hotline', 'nomor layanan', 'petugas', 'operator',
    'staf', 'ramah', 'sopan', 'tidak sopan', 'kasar', 'lambat', 'lelet', 'telat', 'delay', 'cepat tanggap', 'sigap', 'responsif', 'langsung tanggap', 'tidak ditanggapi',
    'diabaikan', 'tidak dilayani', 'di-read doang', 'tidak dibalas', 'sulit dihubungi', 'tidak bisa dihubungi', 'susah kontak', 'antri', 'antrean panjang', 'cuek', 'acuh',
    'tidak peduli', 'tidak membantu', 'tidak profesional', 'amatiran', 'tidak kompeten', 'komplain', 'protes', 'keluhan', 'keluhan keras', 'marah', 'aduan', 'laporan',
    'pengaduan', 'penanganan keluhan', 'solusi lambat', 'tidak ada solusi', 'respon lambat', 'delay response', 'slow respon', 'internet mati', 'putus putus', 'lemot banget',
    'jaringan lemot', 'koneksi putus', 'respons', 'pelayanan', 'layan', 'bantu', 'kontak', 'hubungi', 'keluh', 'aduan', 'lapor', 'support', 'bantuan teknisi',
    'customer care', 'admin', 'call center', 'cepat respon', 'lambat respon', 'lama tanggap', 'tidak ada tanggapan', 'diabaikan', 'cuek', 'marah', 'kecewa pelayanan',
    'buruk pelayanan', 'pelayanan jelek', 'tidak bantu', 'susah dihubungi', 'antri panjang', 'komplain tidak ditanggapi', 'tidak profesional', 'tidak kompeten', 'penanganan',
    'solusi', 'respons cepat', 'layanan', 'penanganan komplain', 'tidak solutif'
]
# Daftar kata kunci untuk mendeteksi aspek 'Produk'
produk_keywords = [
    'layanan utama', 'fitur', 'fungsi', 'performa', 'kinerja', 'perform', 'kualitas', 'mutu', 'standar', 'stabilitas', 'kecepatan', 'loading', 'latency', 'delay', 'lemot',
    'lelet', 'ngelag', 'lamban', 'buffering', 'jaringan', 'coverage', 'area sinyal', 'sinyal', 'sinyal hilang', 'putus-putus', 'lost signal', 'koneksi', 'paket', 'harga', 'biaya',
    'tagihan', 'tarif', 'mahal', 'murah', 'rusak', 'error', 'bug', 'masalah teknis', 'gangguan', 'gagal', 'tidak berfungsi', 'mati total', 'no signal', 'blank', 'reboot', 'restart',
    'crash', 'hang', 'freeze', 'lambat', 'memuaskan', 'oke', 'mantap', 'bagus', 'tidak memuaskan', 'mengecewakan', 'jelek', 'buruk', 'parah', 'sesuai harapan',
    'tidak sesuai harapan', 'paket tidak sesuai', 'tidak seperti iklan', 'tipu paket', 'spesifikasi', 'kapasitas', 'pembaruan', 'update', 'upgrade', 'maintenance', 'uptime',
    'penggunaan', 'pemakaian', 'konsumsi', 'efisiensi', 'irit', 'hemat', 'daya tahan', 'durabilitas', 'kuat', 'internet', 'wifi', 'router', 'modem', 'kuota', 'bandwith',
    'akses', 'akses internet', 'putus', 'down', 'stabil', 'tidak stabil', 'kecepatan internet', 'lemot parah', 'koneksi buruk', 'paket data', 'tagihan bengkak', 'harga mahal',
    'error teknis', 'sering gangguan', 'tidak nyala', 'perbaikan', 'sinyal jelek', 'loading lama', 'buffering terus', 'lag', 'ping tinggi', 'jaringan padat', 'mati mendadak',
    'putus nyambung', 'tidak ada sinyal', 'paket internet', 'harga paket', 'kualitas jaringan', 'stabilitas koneksi', 'gangguan teknis', 'perbaikan jaringan', 'pemadaman', 'internet kencang'
]
# Daftar kata kunci untuk mendeteksi aspek 'Reputasi'
reputasi_keywords = [
    'kepercayaan', 'percaya', 'trust', 'reputasi', 'etika', 'profesionalisme', 'profesional', 'kejujuran', 'janji', 'omongan', 'pernyataan', 'komitmen', 'keseriusan', 'konsisten',
    'transparansi', 'integritas', 'karakter baik', 'tanggung jawab', 'nama baik', 'kredibilitas', 'loyalitas pelanggan', 'pelanggan setia', 'pengguna lama', 'nilai perusahaan',
    'citra perusahaan', 'identitas brand', 'konsistensi', 'itikad baik', 'scam', 'penipu', 'penjebak', 'jebakan', 'penipuan', 'bohong', 'ngibul', 'hoaks', 'menyesatkan',
    'curang', 'trik kotor', 'akal-akalan', 'dusta', 'manipulasi', 'rekayasa', 'tipu-tipu', 'tidak etis', 'tidak bermoral', 'tidak amanah', 'mencurangi', 'pembohongan publik',
    'bukti janji', 'realita tidak sesuai', 'omong kosong', 'testimoni buruk', 'review jelek', 'pengalaman buruk', 'ulasan negatif', 'berita miring', 'gosip negatif',
    'rumor negatif', 'kesan publik', 'pandangan masyarakat', 'opini publik', 'tidak jujur', 'janji palsu', 'tidak konsisten', 'tidak transparan', 'menipu', 'pembohong',
    'curang', 'tidak bertanggung jawab', 'merusak nama baik', 'kredibilitas rendah', 'kehilangan pelanggan', 'tidak terpercaya', 'jebakan harga', 'iklan bohong',
    'mengecewakan janji', 'melanggar janji', 'tidak amanah', 'tidak beretika', 'citra buruk', 'trust issue', 'janji manis', 'bualan', 'penipuan', 'tidak benar',
    'publikasi negatif', 'penilaian buruk', 'pandangan negatif', 'merugikan pelanggan'
]

# Fungsi untuk mendeteksi aspek berdasarkan jumlah kata kunci yang ditemukan
def detect_aspect(text):
    text_lower = str(text).lower()
    # Menghitung kemunculan kata kunci untuk setiap aspek
    counts = {
        'Pelayanan': sum(1 for word in pelayanan_keywords if word in text_lower),
        'Produk': sum(1 for word in produk_keywords if word in text_lower),
        'Reputasi': sum(1 for word in reputasi_keywords if word in text_lower)
    }
    # Jika tidak ada kata kunci yang cocok, default ke 'Produk'
    max_count = max(counts.values())
    if max_count == 0:
        return 'Produk'
    else:
        # Mengembalikan aspek dengan jumlah kata kunci terbanyak
        return max(counts, key=counts.get)

# ====================================================================
# Bagian 4: Endpoint API
# ====================================================================
# Endpoint untuk menganalisis thread Twitter berdasarkan URL
@app.route('/api/analyze-thread', methods=['POST'])
def analyze_thread_endpoint():
    req_data = request.get_json()
    if not req_data or 'thread_url' not in req_data:
        return jsonify({"error": "Permintaan harus menyertakan 'thread_url'."}), 400
    twitter_thread_url = req_data['thread_url']
    
    print(f"🚀 Memulai scraper untuk URL: {twitter_thread_url}")
    twitter_auth_token = "6d11ed1af6de4d2d04055bbe9ae1dfd7ff0649ac" #0f2fccea0675ed3daf67e5276bba8854fbfd6565
    output_filename = "tweets_scraped.csv"
    
    # --- PENTING: Perbaikan Kode Dimulai di Sini ---
    # Path file langsung di direktori root
    file_path = output_filename
    
    # Berikan path file langsung ke perintah 'tweet-harvest'
    command = [
        "npx", "--yes", "tweet-harvest@latest",
        "--thread", twitter_thread_url, "-l", "500", "-o", file_path, "--token", twitter_auth_token
    ]
    # --- Perbaikan Kode Berakhir di Sini ---
    
    try:
        # Jalankan scraper
        subprocess.run(command, check=True, capture_output=True, text=True, shell=True)
    except Exception as e:
        # Menangkap error jika scraper gagal
        return jsonify({"error": "Gagal menjalankan scraper.", "details": str(e)}), 500
    
    # Pengecekan penting untuk memastikan file ada
    if not os.path.exists(file_path):
        return jsonify({
            "error": "File CSV tidak berhasil dibuat oleh scraper.",
            "details": "URL mungkin tidak valid, tidak ada tweet, atau scraper diblokir."
        }), 400

    print(f"🔬 File CSV ditemukan, memulai analisis...")
    try:
        # Proses file yang sudah dibuat
        with open(file_path, 'rb') as f:
            return process_csv_data(f)
    finally:
        # Hapus file setelah selesai
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"🗑️ File sementara '{output_filename}' telah dihapus.")

# Endpoint untuk menganalisis data dari file CSV yang diunggah
@app.route('/analyze_csv', methods=['POST'])
def analyze_csv_endpoint():
    # Validasi input: pastikan ada file yang diunggah
    if 'file' not in request.files:
        return jsonify({"error": "Tidak ada file yang diunggah."}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "Tidak ada file yang dipilih."}), 400
    # Memastikan file berformat .csv
    if file and file.filename.endswith('.csv'):
        # Memanggil fungsi pemrosesan utama dengan file yang diunggah
        return process_csv_data(file)
    else:
        return jsonify({"error": "Format file tidak didukung, harus CSV."}), 400

# Fungsi inti untuk memproses data CSV, melakukan analisis sentimen dan aspek
def process_csv_data(file_object):
    # Memastikan model sudah siap sebelum memproses
    if model_sentiment is None:
        return jsonify({"error": "Model belum siap."}), 500
    try:
        # Membaca konten file CSV ke dalam DataFrame pandas
        file_content = file_object.read().decode('utf-8')
        df = pd.read_csv(io.StringIO(file_content))

        # Menentukan nama kolom yang dibutuhkan
        COMMENT_COL = 'full_text'
        DATE_COL = 'created_at'

        # Memeriksa apakah kolom yang dibutuhkan ada di dalam CSV
        required_cols = [COMMENT_COL, DATE_COL]
        if not all(col in df.columns for col in required_cols):
            missing_cols = [col for col in required_cols if col not in df.columns]
            return jsonify({"error": f"CSV tidak memiliki kolom yang dibutuhkan: {', '.join(missing_cols)}."}), 400

        # Inisialisasi variabel untuk menyimpan hasil dan perhitungan
        results = []
        overall_sentiment_counts = {"Positif": 0, "Negatif": 0}
        aspect_sentiment_counts = {
            "Pelayanan": {"Positif": 0, "Negatif": 0},
            "Produk": {"Positif": 0, "Negatif": 0},
            "Reputasi": {"Positif": 0, "Negatif": 0},
        }

        # Iterasi melalui setiap baris (komentar) dalam DataFrame
        for index, row in df.iterrows():
            comment_raw = str(row.get(COMMENT_COL, ""))
            if not comment_raw:
                continue

            # Bersihkan teks komentar
            clean_comment = clean_text(comment_raw)
            if not clean_comment.strip():
                continue

            # Prediksi sentimen dan deteksi aspek
            predicted_sentiment = model_sentiment.predict([clean_comment])[0]
            sentiment_label = 'Positif' if predicted_sentiment == 'positive' else 'Negatif'
            detected_aspect = detect_aspect(clean_comment)
            tanggal_str = str(row.get(DATE_COL, ''))

            # Akumulasi hasil perhitungan
            overall_sentiment_counts[sentiment_label] += 1
            aspect_sentiment_counts[detected_aspect][sentiment_label] += 1

            # Menyimpan hasil analisis detail per komentar
            results.append({
                "Tanggal": tanggal_str,
                "Komentar": comment_raw,
                "Sentimen": sentiment_label,
                "Aspek": detected_aspect
            })

        # Mengembalikan hasil akhir dalam format JSON
        return jsonify({
            "overallSentimentCounts": overall_sentiment_counts,
            "aspectSentimentCounts": aspect_sentiment_counts,
            "detailedResults": results
        })
    except Exception as e:
        # Menangani kesalahan internal server saat pemrosesan
        print(f"Server Error: {e}", flush=True)
        return jsonify({"error": f"Terjadi kesalahan internal: {str(e)}"}), 500

# Menjalankan aplikasi Flask jika file ini dieksekusi secara langsung
if __name__ == '__main__':
    app.run(debug=True, port=5000)
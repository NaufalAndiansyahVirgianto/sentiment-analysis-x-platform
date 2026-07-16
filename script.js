// Menjalankan skrip setelah seluruh halaman (DOM) selesai dimuat
document.addEventListener('DOMContentLoaded', () => {
    // ====================================================================
    // Bagian 1: Inisialisasi Elemen DOM dan Variabel Global
    // ====================================================================
    // Mengambil elemen-elemen dari HTML untuk dimanipulasi
    const urlInput = document.getElementById('urlInput');
    const analyzeButton = document.getElementById('analyzeButton');
    const inputLabel = document.getElementById('inputLabel');
    const resetButton = document.getElementById('resetButton');
    const dashboardContent = document.getElementById('dashboardContent');
    const emptyDashboardMessage = document.getElementById('emptyDashboardMessage');
    const sentimentTableBody = document.getElementById('sentimentTableBody');
    const prevPageBtn = document.getElementById('prevPageBtn');
    const nextPageBtn = document.getElementById('nextPageBtn');
    const pageInfoSpan = document.getElementById('pageInfo');

    // Variabel untuk menyimpan instance chart dan data hasil analisis
    let overallChart, pelayananChart, produkChart, reputasiChart;
    let allDetailedResults = [];
    let currentPage = 1;
    const rowsPerPage = 5; // Jumlah baris data per halaman tabel

    // Mendaftarkan plugin 'ChartDataLabels' untuk menampilkan label di dalam chart
    Chart.register(ChartDataLabels);

    // ====================================================================
    // Bagian 2: Fungsi-Fungsi Utama
    // ====================================================================

    // Fungsi untuk menghancurkan (menghapus) semua instance chart yang ada
    function destroyCharts() {
        if (overallChart) overallChart.destroy();
        if (pelayananChart) pelayananChart.destroy();
        if (produkChart) produkChart.destroy();
        if (reputasiChart) reputasiChart.destroy();
    }

    // Fungsi utama untuk mengambil data dari URL, mengirim ke backend, dan menampilkan hasilnya
    async function showDashboardFromURL(threadUrl) {
        // Mengubah tampilan UI menjadi mode "loading"
        analyzeButton.textContent = 'Menganalisis...';
        analyzeButton.disabled = true;
        urlInput.disabled = true;
        emptyDashboardMessage.textContent = "Sedang mengambil data & menganalisis, mohon tunggu...";
        emptyDashboardMessage.style.display = 'block';
        dashboardContent.style.display = 'none';

        try {
            // Mengirim request POST ke API backend dengan URL thread
            const response = await fetch('http://127.0.0.1:5000/api/analyze-thread', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ thread_url: threadUrl })
            });

            // Menangani jika respons dari server tidak berhasil (bukan status 200 OK)
            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Terjadi kesalahan saat analisis.');
            }

            // Jika berhasil, proses data JSON yang diterima
            const analysisResults = await response.json();
            emptyDashboardMessage.style.display = 'none';
            dashboardContent.style.display = 'block';

            // Mempersiapkan dashboard dengan data baru
            destroyCharts(); // Hapus chart lama
            renderCharts(analysisResults); // Buat chart baru
            allDetailedResults = analysisResults.detailedResults; // Simpan detail hasil
            currentPage = 1; // Kembali ke halaman pertama
            updateTableAndPagination(); // Perbarui tabel dan paginasi
            
            // Mengubah tampilan input menjadi link sumber data
            inputLabel.innerHTML = `Sumber: <a href="${threadUrl}" target="_blank" rel="noopener noreferrer">${threadUrl}</a>`;
            urlInput.style.display = 'none';
            analyzeButton.style.display = 'none';
            resetButton.style.display = 'inline-block';

        } catch (error) {
            // Menangani error (misal: jaringan, server down)
            console.error('Error:', error);
            alert('Gagal memproses URL: ' + error.message);
            resetDashboard(); // Kembalikan ke tampilan awal jika gagal
        } finally {
            // Blok ini selalu dijalankan, baik berhasil maupun gagal
            analyzeButton.textContent = 'Ambil Data & Analisis';
            analyzeButton.disabled = false;
            urlInput.disabled = false;
        }
    }

    // Fungsi untuk mengembalikan dashboard ke keadaan semula
    function resetDashboard() {
        destroyCharts();
        sentimentTableBody.innerHTML = '';
        allDetailedResults = [];
        currentPage = 1;
        dashboardContent.style.display = 'none';
        emptyDashboardMessage.textContent = "Masukkan URL thread Twitter untuk memulai analisis sentimen.";
        emptyDashboardMessage.style.display = 'block';
        // Mengembalikan tampilan input form seperti semula
        inputLabel.innerHTML = 'Masukkan URL Thread Twitter:';
        urlInput.style.display = 'block';
        analyzeButton.style.display = 'inline-block';
        resetButton.style.display = 'none';
        urlInput.value = '';
        updatePaginationControls();
    }
    
    // ====================================================================
    // Bagian 3: Event Listeners (Menangani Interaksi Pengguna)
    // ====================================================================

    // Event listener untuk tombol "Analisis"
    analyzeButton.addEventListener('click', () => {
        const threadUrl = urlInput.value.trim();
        // Validasi sederhana pada URL input
        if (!threadUrl || !threadUrl.startsWith('https://')) {
            alert('Mohon masukkan URL thread Twitter yang valid.');
            return;
        }
        showDashboardFromURL(threadUrl);
    });

    // Event listener untuk tombol "Reset"
    resetButton.addEventListener('click', resetDashboard);
    
    // ====================================================================
    // Bagian 4: Fungsi untuk Tabel dan Paginasi
    // ====================================================================

    // Fungsi untuk memperbarui isi tabel dan kontrol paginasi
    function updateTableAndPagination() {
        const totalPages = Math.ceil(allDetailedResults.length / rowsPerPage);
        const startIndex = (currentPage - 1) * rowsPerPage;
        const endIndex = startIndex + rowsPerPage;
        const currentRows = allDetailedResults.slice(startIndex, endIndex); // Ambil data untuk halaman saat ini
        populateTable(currentRows); // Tampilkan data di tabel
        updatePaginationControls(totalPages); // Perbarui tombol dan info halaman
    }

    // Fungsi untuk mengisi tabel dengan data yang diterima
    function populateTable(rowsToDisplay) {
        sentimentTableBody.innerHTML = ''; // Kosongkan tabel terlebih dahulu
        if (rowsToDisplay.length === 0) {
            const tr = document.createElement('tr');
            tr.innerHTML = `<td colspan="4" style="text-align: center;">Tidak ada komentar untuk ditampilkan.</td>`;
            sentimentTableBody.appendChild(tr);
            return;
        }
        // Buat baris (tr) untuk setiap data komentar
        rowsToDisplay.forEach(row => {
            const tr = document.createElement('tr');
            const sentimentClass = row.Sentimen === 'Positif' ? 'sentimen-positif' : 'sentimen-negatif';
            tr.innerHTML = `
                <td>${row.Tanggal}</td>
                <td>${row.Komentar}</td>
                <td class="${sentimentClass}">${row.Sentimen}</td>
                <td>${row.Aspek}</td>
            `;
            sentimentTableBody.appendChild(tr);
        });
    }

    // Fungsi untuk mengatur status tombol paginasi (aktif/nonaktif)
    function updatePaginationControls(totalPages = 1) {
        pageInfoSpan.textContent = `Halaman ${currentPage} dari ${totalPages}`;
        prevPageBtn.disabled = currentPage === 1;
        nextPageBtn.disabled = currentPage === totalPages || totalPages === 0;
    }

    // Event listener untuk tombol "Sebelumnya"
    prevPageBtn.addEventListener('click', () => {
        if (currentPage > 1) {
            currentPage--;
            updateTableAndPagination();
        }
    });

    // Event listener untuk tombol "Selanjutnya"
    nextPageBtn.addEventListener('click', () => {
        const totalPages = Math.ceil(allDetailedResults.length / rowsPerPage);
        if (currentPage < totalPages) {
            currentPage++;
            updateTableAndPagination();
        }
    });

    // ====================================================================
    // Bagian 5: Fungsi untuk Merender Chart (Visualisasi Data)
    // ====================================================================

    // Fungsi untuk membuat dan menampilkan semua chart
    function renderCharts(results) {
        // Mengambil warna dari variabel CSS untuk konsistensi tampilan
        const style = getComputedStyle(document.documentElement);
        const positiveColor = style.getPropertyValue('--positive-color').trim();
        const negativeColor = style.getPropertyValue('--negative-color').trim();
        const chartColors = [positiveColor, negativeColor];

        // Opsi konfigurasi umum untuk semua chart agar tidak duplikat kode
        const commonChartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { font: { family: 'Poppins' } } },
                title: { display: false },
                datalabels: { // Konfigurasi untuk plugin ChartDataLabels
                    color: '#fff',
                    font: { size: 16, weight: 'bold', family: 'Poppins' },
                    formatter: (value, ctx) => { // Format label menjadi persentase
                        let sum = ctx.chart.data.datasets[0].data.reduce((a, b) => a + b, 0);
                        const percentage = sum > 0 ? (value * 100 / sum).toFixed(1) : 0;
                        return `${percentage}%`;
                    },
                    anchor: 'center',
                    align: 'center'
                }
            }
        };

        // Membuat chart pie untuk sentimen keseluruhan
        const overallCtx = document.getElementById('overallSentimentChart').getContext('2d');
        overallChart = new Chart(overallCtx, {
            type: 'pie',
            data: {
                labels: ['Positif', 'Negatif'],
                datasets: [{
                    label: 'Sentimen Keseluruhan',
                    data: [results.overallSentimentCounts.Positif, results.overallSentimentCounts.Negatif],
                    backgroundColor: chartColors,
                    borderColor: '#fff',
                    borderWidth: 2,
                }]
            },
            options: commonChartOptions
        });

        // Fungsi bantuan untuk membuat chart aspek (Pelayanan, Produk, Reputasi)
        const createAspectChart = (chartId, aspectName, counts) => {
            const ctx = document.getElementById(chartId).getContext('2d');
            const data = {
                labels: ['Positif', 'Negatif'],
                datasets: [{
                    label: `Sentimen ${aspectName}`,
                    data: [counts.Positif || 0, counts.Negatif || 0],
                    backgroundColor: chartColors,
                    borderColor: '#fff',
                    borderWidth: 2,
                }]
            };
            return new Chart(ctx, { type: 'pie', data: data, options: commonChartOptions });
        };
        
        // Objek untuk memetakan nama aspek ke elemen card-nya
        const aspectCards = {
            'Pelayanan': document.querySelector('#pelayananChart').closest('.card'),
            'Produk': document.querySelector('#produkChart').closest('.card'),
            'Reputasi': document.querySelector('#reputasiChart').closest('.card'),
        };

        // Loop untuk membuat chart aspek hanya jika ada datanya
        for (const aspectName in aspectCards) {
            const cardElement = aspectCards[aspectName];
            const counts = results.aspectSentimentCounts[aspectName];
            // Tampilkan card dan buat chart jika ada data sentimen (positif atau negatif > 0)
            if (cardElement && counts && (counts.Positif > 0 || counts.Negatif > 0)) {
                cardElement.style.display = 'flex';
                if (aspectName === 'Pelayanan') pelayananChart = createAspectChart('pelayananChart', aspectName, counts);
                else if (aspectName === 'Produk') produkChart = createAspectChart('produkChart', aspectName, counts);
                else if (aspectName === 'Reputasi') reputasiChart = createAspectChart('reputasiChart', aspectName, counts);
            } else if (cardElement) {
                // Sembunyikan card jika tidak ada data untuk aspek tersebut
                cardElement.style.display = 'none';
            }
        }
    }
});
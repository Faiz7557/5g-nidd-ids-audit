export type TourStep = { target?: string; en: string; id: string };

// `target` = data-tour value. Steps whose target is missing on the page are skipped.
export const TOUR: Record<string, TourStep[]> = {
  "/": [
    { en: "Welcome. 99% accuracy in the lab is not permission to deploy at another base station.", id: "Selamat datang. Akurasi 99% di lab bukan izin pasang di base station lain." },
    { target: "config", en: "Pick the IDS you want to deploy", id: "Pilih IDS yang mau dipasang" },
    { target: "verdict", en: "This is the answer, with the strongest reason", id: "Ini jawabannya, dengan alasan terkuat" },
    { target: "gates", en: "Five traps we check", id: "Lima jebakan yang kami periksa" },
    { target: "budget", en: "Adjust to your NOC team capacity", id: "Sesuaikan dengan kapasitas tim NOC Anda" },
    { target: "ask", en: "Ask anything about this page", id: "Tanya apa saja tentang halaman ini" },
  ],
  "/illusion": [
    { target: "ladder", en: "Click each layer, from the reported number to the verdict", id: "Klik setiap lapis, dari angka yang dilaporkan sampai vonis" },
    { target: "evidence-link", en: "Every number has evidence", id: "Setiap angka punya bukti" },
    { target: "verdicts", en: "How many configurations are truly Ready?", id: "Berapa konfigurasi yang benar-benar Siap?" },
  ],
  "/replay": [
    { target: "replay-controls", en: "Choose the configuration and speed, then play", id: "Pilih konfigurasi dan kecepatan, lalu putar" },
    { target: "replay-feed", en: "Mark each alarm true or false", id: "Tandai alarm benar atau palsu" },
    { target: "ttl-toggle", en: "Turn TTL off and watch SYN Flood", id: "Matikan TTL dan lihat SYN Flood" },
  ],
  "/evidence": [
    { target: "filters", en: "Filter the runs", id: "Saring run" },
    { target: "table", en: "One row per configuration", id: "Satu baris per konfigurasi" },
    { target: "cm", en: "Rows are the true type, columns are the guess", id: "Baris = jenis sebenarnya, kolom = tebakan" },
  ],
  "/trust": [
    { target: "findings", en: "What we found in the data", id: "Temuan pada data" },
    { target: "protocol", en: "Six steps NIDD Gate runs", id: "Enam langkah yang dijalankan NIDD Gate" },
    { target: "pitfalls", en: "Common pitfalls", id: "Jebakan umum" },
  ],
  "/check": [
    { target: "drop", en: "Drop your CSV here", id: "Letakkan CSV Anda di sini" },
    { target: "samples", en: "No data yet? Use a sample", id: "Belum punya data? Pakai sampel" },
    { target: "progress", en: "Eight checks run in order", id: "Delapan cek berjalan berurutan" },
  ],
};

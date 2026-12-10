export type TourStep = {
  key: string;
  route: string;
  target?: string;
  inSidebar?: boolean;
  category: { en: string; id: string };
  title: { en: string; id: string };
  en: string;
  id: string;
};

// Cross-page guided walkthrough triggered on demand via CTA, Tour button, or Alt+T.
export const CROSS_PAGE_TOUR: TourStep[] = [
  {
    key: "welcome",
    route: "/readiness",
    category: { en: "Overview", id: "Ringkasan" },
    title: { en: "Welcome to NIDD Gate", id: "Selamat datang di NIDD Gate" },
    en: "99% accuracy in the lab is not permission to deploy at another base station. Let us walk through each feature in 10 quick steps.",
    id: "Akurasi 99% di lab bukan izin pasang di base station lain. Mari jelajahi setiap fitur dalam 10 langkah singkat.",
  },
  {
    key: "config",
    route: "/readiness",
    target: "config",
    inSidebar: true,
    category: { en: "Readiness", id: "Kesiapan" },
    title: { en: "Configure the IDS", id: "Konfigurasi IDS" },
    en: "Pick the model, feature set, cleaned or original data, and test direction in the sidebar. Every switch updates the verdict immediately.",
    id: "Pilih model, set fitur, data bersih atau asli, dan arah uji di sidebar. Setiap perubahan langsung memperbarui vonis seketika.",
  },
  {
    key: "verdict",
    route: "/readiness",
    target: "verdict",
    category: { en: "Readiness", id: "Kesiapan" },
    title: { en: "Clear deployment verdict", id: "Vonis kesiapan yang tegas" },
    en: "See Ready, Validate first, or Not ready at a glance, paired with the strongest reason found across base stations.",
    id: "Lihat status Siap, Validasi dulu, atau Tidak siap secara instan, lengkap dengan alasan terkuat lintas base station.",
  },
  {
    key: "gates",
    route: "/readiness",
    target: "gates",
    category: { en: "Audit", id: "Audit" },
    title: { en: "Five audit gates", id: "Lima gate audit" },
    en: "Each gate checks one deployment trap: label leaks, score drop across sites, missed attack types, and TTL shortcuts.",
    id: "Setiap gate memeriksa satu jebakan: bocoran label, penurunan skor di BS lain, serangan yang lolos, hingga jalan pintas TTL.",
  },
  {
    key: "budget",
    route: "/readiness",
    target: "budget",
    inSidebar: true,
    category: { en: "Operations", id: "Operasional" },
    title: { en: "NOC false alarm budget", id: "Anggaran alarm tim NOC" },
    en: "Set how many false alarms per hour your NOC team can handle and observe how the readiness gates respond.",
    id: "Sesuaikan berapa banyak alarm palsu per jam yang sanggup ditangani tim NOC Anda dan lihat respons gate kesiapannya.",
  },
  {
    key: "trust",
    route: "/trust",
    target: "findings",
    category: { en: "Data Trust", id: "Data Trust" },
    title: { en: "Eight traps in official data", id: "Delapan jebakan di data resmi" },
    en: "Before training any model, we audited the official 5G-NIDD dataset and mapped 8 structural traps to a 6-step protocol.",
    id: "Sebelum melatih model, kami mengaudit dataset resmi 5G-NIDD dan memetakan 8 jebakan struktural ke protokol 6 langkah.",
  },
  {
    key: "replay",
    route: "/replay",
    target: "replay-controls",
    inSidebar: true,
    category: { en: "NOC Simulation", id: "Simulasi NOC" },
    title: { en: "Live NOC Replay", id: "Simulasi Replay NOC" },
    en: "Stream 25,000 real flows up to 60x speed, triage alarms, and toggle TTL features to see both caught attacks and false alarms.",
    id: "Putar ulang 25.000 flow nyata hingga kecepatan 60×, lakukan triase alarm, dan uji efek TTL terhadap serangan serta alarm palsu.",
  },
  {
    key: "evidence",
    route: "/evidence",
    target: "table",
    category: { en: "Evidence", id: "Bukti" },
    title: { en: "243 Kaggle experiments", id: "243 eksperimen Kaggle" },
    en: "Explore all 79 configurations, sort by per-flow macro-F1 or false alarms, and inspect full confusion matrices.",
    id: "Telusuri 79 konfigurasi eksperimen, urutkan menurut macro-F1 per flow atau alarm palsu, dan buka matriks kebingungan lengkapnya.",
  },
  {
    key: "check",
    route: "/check",
    target: "check-drop",
    category: { en: "Self Check", id: "Cek Mandiri" },
    title: { en: "Check your own CSV", id: "Cek data CSV Anda" },
    en: "Drop an Argus CSV from your base station or try our BS1/BS2 samples through 8 automated data integrity checks.",
    id: "Taruh CSV Argus dari base station Anda atau coba sampel BS1/BS2 melalui 8 pemeriksaan integritas data otomatis.",
  },
  {
    key: "ask",
    route: "/readiness",
    target: "ask",
    category: { en: "Assistant", id: "Asisten" },
    title: { en: "Ask AI & quick search", id: "Tanya AI & cari cepat" },
    en: "Click Ask to question the numbers on any page, or press Ctrl+K anytime to jump to a class, finding, or run.",
    id: "Klik Tanya untuk menanyakan angka di halaman mana pun, atau tekan Ctrl+K kapan saja untuk menuju kelas, temuan, atau run.",
  },
];

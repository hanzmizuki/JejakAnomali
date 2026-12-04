/* course-data.js — "Kenali Penipuan" short course: 4 lessons, each with one
 * quick tip and 2–3 practice messages (real-message style, like the quiz).
 * Runs fully in the browser. Names/numbers made up; scam domains are fake
 * on purpose. Explanations BM + EN, flags are exact substrings of `text`. */

export const COURSE = [
  {
    id: "msgs",
    icon: "message",
    tip: {
      ms: "Penghantar boleh dipalsukan — nombor/nama bukan bukti. Hanya tiga benda penting: pautan, permintaan (TAC/PIN/bayaran), dan desakan. Bank & kerajaan tidak minta nombor rahsia dan tidak hantar pautan untuk 'selamatkan akaun'.",
      en: "Senders can be faked — the number/name proves nothing. Only three things matter: the link, the ask (TAC/PIN/payment), and the rush. Banks & government never ask for secret numbers and never send 'save your account' links.",
    },
    questions: [
      {
        channel: "SMS", from: "62033", time: "09:14",
        text: "RM0 Maybank: Akaun anda telah disekat sementara. Sila kemas kini maklumat anda di http://maybank2u-my.top dalam masa 24 jam untuk elak akaun ditutup.",
        answer: "scam",
        flags: [
          { q: "maybank2u-my.top", ms: "Domain palsu — laman sebenar ialah maybank2u.com.my.", en: "Fake domain — the real site is maybank2u.com.my." },
          { q: "dalam masa 24 jam", ms: "Desak supaya anda panik.", en: "Rushes you into panicking." },
        ],
        why: { ms: "Bank tidak akan suruh anda klik pautan untuk buka akaun.",
          en: "Banks never ask you to tap a link to unblock an account." },
      },
      {
        channel: "SMS", from: "66300", time: "14:02",
        text: "RM0 Maybank: Your TAC for fund transfer of RM150.00 to ALI BIN AHMAD is 482913. Do not share this TAC with anyone. If you did not request this, call 1-300-88-6688.",
        answer: "safe",
        flags: [
          { q: "Do not share this TAC with anyone", ms: "Bank sebenar sentiasa pesan jangan kongsi TAC.", en: "Real banks always tell you never to share a TAC." },
        ],
        why: { ms: "SMS TAC biasa untuk pindahan yang anda buat — tiada pautan.",
          en: "A normal TAC for your own transfer — no link." },
      },
      {
        channel: "WhatsApp", from: "+60 11-2345 8890", time: "20:31",
        text: "Assalamualaikum, dijemput hadir ke majlis perkahwinan anak kami. Sila buka kad jemputan: Jemputan_Majlis_Aiman_Siti.apk",
        answer: "scam",
        flags: [
          { q: "Jemputan_Majlis_Aiman_Siti.apk", ms: "Fail .apk ialah aplikasi — boleh curi SMS/TAC anda.", en: ".apk is an app — it can steal your SMS/TAC." },
        ],
        why: { ms: "Kad kahwin sebenar ialah gambar atau PDF, bukan aplikasi.",
          en: "Real wedding cards are pictures or PDFs, not apps." },
      },
    ],
  },
  {
    id: "links",
    icon: "link",
    tip: {
      ms: "Pautan pendek dan domain menyamar menyembunyikan destinasi sebenar. Semak ejaan domain hujung sekali (contoh: .com.my rasmi vs .top/.xyz palsu), dan ingat: QR untuk BAYAR menghantar wang KELUAR — anda tidak boleh 'terima' duit dengan mengimbas QR orang lain.",
      en: "Short links and lookalike domains hide the real destination. Check the domain spelling once (official .com.my vs fake .top/.xyz), and remember: scanning a QR to PAY sends money OUT — you can never 'receive' money by scanning someone's QR.",
    },
    questions: [
      {
        channel: "SMS", from: "+60 17-882 1043", time: "08:05",
        text: "Pos Laju: Bungkusan anda tertahan di gudang kerana alamat tidak lengkap. Sila bayar caj RM2.80 di poslaju-my.com/track sebelum dipulangkan.",
        answer: "scam",
        flags: [
          { q: "poslaju-my.com", ms: "Bukan laman rasmi Pos Malaysia (pos.com.my).", en: "Not Pos Malaysia's official site (pos.com.my)." },
          { q: "RM2.80", ms: "Jumlah kecil supaya anda tak fikir panjang.", en: "A tiny amount so you don't think twice." },
        ],
        why: { ms: "Kurier sebenar tidak minta bayar melalui pautan dalam SMS.",
          en: "Real couriers never ask you to pay via a link in an SMS." },
      },
      {
        channel: "QR", from: "Kod QR (stiker)", time: "—",
        text: "Kod QR bertulis 'Saman JPJ — RM300. Bayar segera.' Tertera domain: myjpj-saman.com",
        answer: "scam",
        flags: [
          { q: "myjpj-saman.com", ms: "JPJ tidak guna stiker QR di cermin kereta.", en: "JPJ does not put QR stickers on windscreens." },
        ],
        why: { ms: "Stiker QR sapu pada tempat letak kereta ialah penipuan — semak saman di laman JPJ rasmi atau MyJPJ.",
          en: "Sticker-swap QRs on car parks are scams — check summons on the official JPJ site or MyJPJ." },
      },
      {
        channel: "WhatsApp", from: "Kedai kopi", time: "—",
        text: "Kedai tunjuk kod QR DuitNow untuk anda bayar minuman RM12.80. Nama yang tertera: KEDAI KOPI PAK ALI.",
        answer: "safe",
        flags: [
          { q: "KEDAI KOPI PAK ALI", ms: "Nama kedai sebenar tertera — semak nama sebelum bayar.", en: "The real shop name is shown — check the name before paying." },
        ],
        why: { ms: "QR kaunter ialah cara biasa bayar. Pastikan nama dan jumlah betul dalam app bank anda sebelum sahkan.",
          en: "Counter QRs are a normal way to pay. Confirm the name and amount in your banking app before approving." },
      },
    ],
  },
  {
    id: "calls",
    icon: "phone",
    tip: {
      ms: "Panggilan 'polis/bank/mahkamah' yang buat anda takut ialah Macau scam. Dua peraturan: (1) mereka tidak boleh 'sekat' akaun anda melalui telefon, (2) tidak wujud 'akaun selamat'. Letak sahaja telefon dan telefon balik nombor rasmi sendiri.",
      en: "'Police/bank/court' calls that frighten you are Macau scams. Two rules: (1) nobody can 'freeze' your account over the phone, (2) there is no 'safe account'. Just hang up and call the official number yourself.",
    },
    questions: [
      {
        channel: "Panggilan", from: "+60 3-2xxx xxxx", time: "10:22",
        text: "\"Ini Sarjan Azman dari IPD Dang Wangi. Nama anda digunakan untuk buka akaun keldai. Pindahkan simpanan ke akaun siasatan kami sekarang supaya wang anda selamat.\"",
        answer: "scam",
        flags: [
          { q: "akaun siasatan", ms: "Polis tidak ada 'akaun siasatan' untuk wang anda.", en: "Police have no 'investigation account' for your money." },
          { q: "sekarang", ms: "Desakan supaya anda tak sempat semak.", en: "Pressure so you can't verify." },
        ],
        why: { ms: "Polis tidak akan meminta anda pindah wang melalui telefon. Letak dan telefon balik balai polis.",
          en: "Police never ask you to transfer money over the phone. Hang up and call the station back." },
      },
      {
        channel: "Panggilan", from: "Bank (tertera)", time: "16:40",
        text: "\"Puan, ini Maybank. Kami kesan cubaan log masuk dari peranti baru. Untuk keselamatan, sila buka app Maybank2u sendiri dan tukar kata laluan jika perlu.\"",
        answer: "safe",
        flags: [
          { q: "buka app Maybank2u sendiri", ms: "Bank sebenar suruh anda guna app sendiri — bukan beri maklumat melalui telefon.", en: "A real bank tells you to use the app yourself — not to hand over details on the phone." },
        ],
        why: { ms: "Tiada permintaan maklumat rahsia. Bank sebenar arahkan anda log masuk sendiri.",
          en: "No request for secrets. A real bank directs you to log in yourself." },
      },
    ],
  },
  {
    id: "money",
    icon: "trending",
    tip: {
      ms: "Dua jebakan wang paling biasa: 'kerja mudah gaji tinggi' yang minta deposit, dan 'pelaburan dijamin untung'. Ingat satu ayat: kalau perlu BAYAR dulu untuk MULA atau UNTUNG 'dijamin' — itu penipuan.",
      en: "The two most common money traps: 'easy job, high pay' that asks for a deposit, and 'guaranteed' investments. Remember one sentence: if you must PAY first to START, or profits are 'guaranteed' — it's a scam.",
    },
    questions: [
      {
        channel: "WhatsApp", from: "Aina (HR)", time: "11:05",
        text: "Kerja sambilan beri rating hotel, RM150-RM500 sehari. Berminat? Hantar IC dan bank in deposit RM50 untuk tempah slot.",
        answer: "scam",
        flags: [
          { q: "RM150-RM500 sehari", ms: "Gaji terlalu tinggi untuk kerja mudah.", en: "Pay far too high for easy work." },
          { q: "deposit RM50", ms: "Kerja sebenar tidak minta bayar dulu.", en: "Real jobs never charge you first." },
        ],
        why: { ms: "Corak 'task scam': bayar deposit, kemudian disuruh deposit lagi untuk 'keluar komisen'.",
          en: "Task-scam pattern: pay a deposit, then keep paying to 'unlock' your commission." },
      },
      {
        channel: "Telegram", from: "VIP Signal", time: "19:58",
        text: "Sertai kumpulan VIP forex kami. Pulangan 15% seminggu dijamin. Deposit USDT untuk mula.",
        answer: "scam",
        flags: [
          { q: "dijamin", ms: "Tiada pelaburan yang boleh jamin pulangan.", en: "No investment can guarantee returns." },
          { q: "15% seminggu", ms: "Pulangan mustahil tinggi.", en: "Impossibly high returns." },
        ],
        why: { ms: "Pelaburan berlesen tidak jamin untung dan tidak ambil deposit melalui Telegram.",
          en: "Licensed investments never guarantee profits or take deposits over Telegram." },
      },
      {
        channel: "E-mel", from: "HR Hotel", time: "09:30",
        text: "Thank you for applying for the Weekend Concierge role. Your interview is confirmed for Saturday 10am. Please bring your IC and resume.",
        answer: "safe",
        flags: [
          { q: "interview is confirmed", ms: "Temuduga sebenar di tempat kerja — tiada bayaran.", en: "A real interview at the workplace — no payment." },
        ],
        why: { ms: "Tawaran kerja sebenar: temuduga depan-depan, tiada deposit.",
          en: "A genuine offer: in-person interview, no deposit." },
      },
    ],
  },
];

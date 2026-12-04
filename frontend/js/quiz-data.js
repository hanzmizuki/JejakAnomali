/* quiz-data.js — "Penipuan atau Bukan?" questions for /learn.html.
 * Messages are shown exactly as people receive them (in the language the
 * sender used); explanations are BM + EN. `flags` are exact substrings of
 * `text` that get highlighted after the user answers. Names and numbers are
 * made up; brand domains in scam examples are fake on purpose. */
export const QUIZ = [
  {
    id: "bank-sms",
    channel: "SMS", from: "62033", time: "09:14",
    text: "RM0 Maybank: Akaun anda telah disekat sementara. Sila kemas kini maklumat anda di http://maybank2u-my.top dalam masa 24 jam untuk elak akaun ditutup.",
    answer: "scam",
    flags: [
      { q: "maybank2u-my.top", ms: "Domain palsu. Laman sebenar ialah maybank2u.com.my.", en: "Fake domain. The real site is maybank2u.com.my." },
      { q: "dalam masa 24 jam", ms: "Desak anda supaya panik dan tak sempat fikir.", en: "Rushes you so you panic and don't think." },
    ],
    why: { ms: "\"RM0\" di depan tidak bermakna SMS itu sah — penipu tiru format bank. Bank tidak akan suruh anda klik pautan untuk buka akaun.",
      en: "\"RM0\" at the start doesn't make it real — scammers copy bank formats. Banks never ask you to tap a link to unblock an account." },
  },
  {
    id: "real-tac",
    channel: "SMS", from: "66300", time: "14:02",
    text: "RM0 Maybank: Your TAC for fund transfer of RM150.00 to ALI BIN AHMAD is 482913. Do not share this TAC with anyone. If you did not request this, call 1-300-88-6688.",
    answer: "safe",
    flags: [
      { q: "Do not share this TAC with anyone", ms: "Bank sebenar sentiasa pesan jangan kongsi TAC.", en: "Real banks always tell you never to share a TAC." },
    ],
    why: { ms: "Ini SMS TAC biasa untuk pindahan yang ANDA sendiri buat. Tiada pautan. Tetapi jika anda tidak buat pindahan ini, jangan beri kod ini kepada sesiapa.",
      en: "This is a normal TAC for a transfer YOU made. There is no link. If you didn't make this transfer, never give the code to anyone." },
  },
  {
    id: "apk",
    channel: "WhatsApp", from: "+60 11-2345 8890", time: "20:31",
    text: "Assalamualaikum, dijemput hadir ke majlis perkahwinan anak kami. Sila buka kad jemputan: Jemputan_Majlis_Aiman_Siti.apk",
    answer: "scam",
    flags: [
      { q: "Jemputan_Majlis_Aiman_Siti.apk", ms: "Fail .apk ialah aplikasi, bukan kad. Ia boleh curi SMS dan TAC anda.", en: ".apk is an app, not a card. It can steal your SMS and TAC codes." },
    ],
    why: { ms: "Dihantar dari nombor yang tidak dikenali. Kad kahwin sebenar ialah gambar atau PDF — jangan sesekali pasang fail .apk dari chat.",
      en: "Sent from an unknown number. Real wedding cards are pictures or PDFs — never install an .apk file from a chat." },
  },
  {
    id: "lhdn-refund",
    channel: "SMS", from: "LHDN", time: "11:47",
    text: "LHDNM: Bayaran balik cukai pendapatan anda bagi tahun taksiran 2025 telah dikreditkan ke akaun bank anda. Terima kasih.",
    answer: "safe",
    flags: [
      { q: "telah dikreditkan ke akaun bank anda", ms: "Hanya makluman — tiada pautan, tiada bayaran, tiada apa perlu ditekan.", en: "Just a notice — no link, no payment, nothing to tap." },
    ],
    why: { ms: "Tiada pautan dan tiada permintaan. Jika ragu, semak sendiri di MyTax atau akaun bank anda — bukan melalui mesej.",
      en: "No link and no request. If unsure, check MyTax or your bank account yourself — not through the message." },
  },
  {
    id: "parcel",
    channel: "SMS", from: "+60 17-882 1043", time: "08:05",
    text: "Pos Laju: Bungkusan anda tertahan di gudang kerana alamat tidak lengkap. Sila bayar caj RM2.80 di poslaju-my.com/track sebelum dipulangkan.",
    answer: "scam",
    flags: [
      { q: "poslaju-my.com", ms: "Bukan laman rasmi Pos Malaysia (pos.com.my).", en: "Not Pos Malaysia's official site (pos.com.my)." },
      { q: "Sila bayar caj RM2.80", ms: "Jumlah kecil supaya anda tak fikir panjang — tujuan sebenar ialah curi maklumat kad.", en: "A tiny amount so you don't think twice — the real goal is your card details." },
    ],
    why: { ms: "Kurier tidak minta bayaran melalui pautan SMS. Semak nombor tracking sendiri di app atau laman rasmi.",
      en: "Couriers don't ask for payment via SMS links. Check the tracking number yourself in the official app or site." },
  },
  {
    id: "macau",
    channel: "WhatsApp", from: "Insp. Rahman (PDRM)", time: "16:20",
    text: "Ini Inspektor Rahman dari Bukit Aman. Akaun bank anda terlibat dalam kes pengubahan wang haram. Jangan beritahu sesiapa termasuk keluarga. Pindahkan wang anda ke akaun selamat kami untuk siasatan.",
    answer: "scam",
    flags: [
      { q: "Jangan beritahu sesiapa termasuk keluarga", ms: "Mahu asingkan anda supaya tiada orang halang.", en: "Wants to isolate you so no one can stop it." },
      { q: "akaun selamat", ms: "Tiada 'akaun selamat'. Polis tidak akan minta anda pindah wang.", en: "There is no 'safe account'. Police never ask you to move money." },
    ],
    why: { ms: "Ini 'Macau scam'. Polis sebenar tidak hubungi melalui WhatsApp untuk minta wang. Letak telefon dan hubungi balai polis berhampiran.",
      en: "This is a 'Macau scam'. Real police don't contact you on WhatsApp to ask for money. Hang up and call your nearest police station." },
  },
  {
    id: "friend",
    channel: "WhatsApp", from: "Adik", time: "21:08",
    text: "Mak, Sabtu ni adik balik kampung naik bas pagi. Nak kirim apa-apa dari KL tak?",
    answer: "safe",
    flags: [
      { q: "Nak kirim apa-apa dari KL tak?", ms: "Perbualan biasa dari nombor yang dikenali — tiada minta wang atau kod.", en: "Normal chat from a known contact — no money or codes asked." },
    ],
    why: { ms: "Dari nombor yang sudah disimpan, tiada pautan, tiada wang, tiada desakan. Ini mesej biasa.",
      en: "From a saved contact, no link, no money, no rush. This is a normal message." },
  },
  {
    id: "new-number",
    channel: "WhatsApp", from: "+60 13-450 7721", time: "22:47",
    text: "Mak, ni nombor baru adik. Phone lama rosak. Boleh tolong transfer RM800 dulu? Urgent sangat, esok adik bayar balik. Jangan call dulu, adik tengah meeting.",
    answer: "scam",
    flags: [
      { q: "ni nombor baru adik", ms: "'Nombor baru' dari nombor yang tidak dikenali — helah biasa.", en: "A 'new number' from an unknown number — a common trick." },
      { q: "Jangan call dulu", ms: "Halang anda daripada sahkan dengan suara.", en: "Stops you from checking by voice." },
      { q: "Urgent sangat", ms: "Desak supaya anda tak sempat fikir.", en: "Rushes you." },
    ],
    why: { ms: "Sebelum bayar, telefon nombor LAMA anak anda atau tanya ahli keluarga lain. Penipu takut panggilan suara.",
      en: "Before paying, call your child's OLD number or ask another family member. Scammers avoid voice calls." },
  },
  {
    id: "job",
    channel: "Telegram", from: "HR Recruit MY", time: "13:33",
    text: "Hai! Kerja part-time dari rumah: like video YouTube, gaji RM80–RM300 sehari. Deposit RM50 untuk aktifkan akaun. Slot terhad hari ini sahaja!",
    answer: "scam",
    flags: [
      { q: "Deposit RM50 untuk aktifkan akaun", ms: "Kerja sebenar tidak minta anda bayar dulu.", en: "Real jobs never ask you to pay first." },
      { q: "gaji RM80–RM300 sehari", ms: "Terlalu mudah untuk gaji setinggi ini.", en: "Too easy for pay this high." },
      { q: "Slot terhad hari ini sahaja!", ms: "Desakan masa.", en: "Time pressure." },
    ],
    why: { ms: "Ini 'task scam'. Mula-mula mereka bayar sedikit untuk dapat kepercayaan, kemudian minta deposit lebih besar.",
      en: "This is a 'task scam'. They pay a little first to win trust, then ask for bigger deposits." },
  },
  {
    id: "money-packet",
    channel: "WhatsApp", from: "Group Kawan Sekolah", time: "22:59",
    text: "Nih sedikit rezeki buat korang, semoga bermanfaat 🥰 Tebus Money Packet TNG di sini: https://tng-h18.rewardh5.web.id",
    answer: "scam",
    flags: [
      { q: "tng-h18.rewardh5.web.id", ms: "Money Packet sebenar hanya di cdn.tngdigital.com.my. Ini laman percuma (.web.id).", en: "Real Money Packets are only on cdn.tngdigital.com.my. This is a free site (.web.id)." },
      { q: "Nih sedikit rezeki", ms: "Umpan wang percuma, selalunya dari akaun kawan yang sudah digodam.", en: "Free-money bait, often from a friend's hacked account." },
    ],
    why: { ms: "Pautan ini minta anda log masuk TNG — kemudian akaun anda dikosongkan. Tebus angpow hanya dalam app TNG sendiri.",
      en: "The link asks you to log in to TNG — then your account is emptied. Only claim angpows inside the TNG app itself." },
  },
];

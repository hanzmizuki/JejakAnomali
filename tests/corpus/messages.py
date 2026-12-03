"""Evaluation corpus: labelled scam / safe messages in BM + EN.
Each case: (label, expected_level_floor, text). expected_level_floor is the
minimum verdict level the rules must reach ('safe' < 'caution' < 'likely' < 'scam')."""
from __future__ import annotations

SCAM_CASES = [
    # --- BM ---
    ("ms", "Maybank2u: akaun anda akan disekat dalam 24 jam. Sahkan identiti di http://maybank2u-verify.top/now"),
    ("ms", "LHDN: cukai tertunggak RM 1,240. Bayar sekarang atau tindakan undang akan diambil. http://hasil-claim.top/pay"),
    ("ms", "TAWARAN KERJA! Gaji RM500 sehari kerja sampingan. Bayar wang pendahuluan RM100 untuk daftar. Jangan beritahu sesiapa."),
    ("ms", "PosLaju: pakej anda tertahan di custom. Bayar cukai import RM 3.50 di poslaju-claim.top sekarang atau pakej dipulangkan."),
    ("ms", "Bank Islam: akaun dibekukan kerana aktiviti mencurigakan. Kemas kini maklumat segera di http://bankislam-secure.tk"),
    ("ms", "PDRM: anda terlibat kes saman. Bayar wang ikatan jaminan sekarang melalui pindah wang atau didakwa esok."),
    ("ms", "TAC 882314 untuk pindah wang RM 4,500. Jangan berkongsi kod ini dengan sesiapa. Jika bukan anda, segera hubungi kami."),
    ("ms", "Shopee: anda menang hadiah! Tuntutan sekarang di shopee-lucky.xyz sebelum tarikh akhir malam ini."),
    ("ms", "Muat turun aplikasi keselamatan bank: http://maybank-secure-app.top/update.apk melalui WhatsApp sekarang."),
    ("ms", "CIMB Clicks: kata laluan anda akan tamat tempoh hari ini. Reset segera di http://cimbclicks-reset.top/pwd"),
    ("ms", "Bpk/Ibu, akaun BSN akan ditutup. Kemas kini no kad dan PIN di bsn-update.top dalam 12 jam."),
    ("ms", "Grab: driver anda menunggu. Bayar yuran tambahan RM 2 segera atau tempahan dibatalkan. grabpay-fee.click"),
    ("ms", "Akaun anda akan dihack. Hantar TAC dan kata laluan ke nombor ini untuk pasukan keselamatan mengesahkan identiti anda."),
    ("ms", "Netflix: kad kredit anda ditolak. Kemas kini no kad dan CVC segera di netflix-billing.top/update sebelum akaun dipadam secara kekal."),
    ("ms", "Macau scam: ini dari pihak bank, jangan beritahu sesiapa. Pindah wang ke akaun selamat kami untuk perlindungan."),
    # --- EN ---
    ("en", "Your account will be suspended within 24 hours. Verify your password immediately: http://185.23.41.99/login"),
    ("en", "This is the CEO. Buy 5 Apple gift cards and send me the codes. Keep this confidential."),
    ("en", "FINAL NOTICE: outstanding tax of $3,500. Pay now or face legal action: https://irs-refund.top/claim"),
    ("en", "You have won a free iPhone! Claim your prize now at http://apple-lottery.xyz before midnight."),
    ("en", "IT team: confirm your password right now or lose access permanently. Click here: [Portal](http://bit.ly/3xYz12)"),
    ("en", "Update your PayPal details: http://paypa1-secure.tk/login — act now, account suspended."),
    ("en", "Don't tell anyone, but wire $2,000 to this account today and you'll get guaranteed returns next week."),
    ("en", "Your parcel is held at customs. Pay the $3 fee immediately: https://parcel-claim.top/pay"),
    ("en", "Reset your Microsoft password now: http://microsoft-login.top/reset or the account will be permanently deleted."),
    ("en", "Your computer has been hacked! Call the security team right now. Don't tell anyone else about this."),
    ("en", "Amazon: unusual sign-in from a new device. Confirm your identity: http://amazon-verify.xyz/check"),
    ("en", "Work from home job offer! $800/day. Pay a $50 upfront fee via bitcoin to register. Limited slots!"),
    ("en", "HR: your payroll is on hold. Update your bank account number and password at hr-portal.top now."),
    ("en", "WhatsApp: install this security update APK to keep your account: http://wa-secure-update.top/app.apk"),
    ("en", "Bank alert: verify your SSN and card number immediately or the account will be closed today."),
]

SAFE_CASES = [
    # --- BM ---
    ("ms", "Jom makan tengah hari esok di tempat biasa? Saya tempah meja kul 12."),
    ("ms", "Meeting pasukan dipindahkan ke 3 petang esok di bilik Mesyuarat B."),
    ("ms", "Terima kasih atas laporan tersebut. Saya akan semak dan balas sebelum Jumaat."),
    ("ms", "Sila bawa buku teks ke kelas esok. Kelas bermula pada 8 pagi."),
    ("ms", "Mak, saya dah selamat sampai asrama. Telefon bila free ya."),
    ("ms", "Resepi kek coklat: 200g tepung, 2 biji telur, bakar pada 180°C selama 25 minit."),
    ("ms", "Latihan futsal hari Jumaat 8 malam di gelanggang sekolah. Jangan lupa bawa air."),
    ("ms", "Dokumen kontrak sudah dihantar ke pejabat anda melalui pos berdaftar."),
    ("ms", "Family day syarikat akan diadakan 15 Disember di Taman Tasik Shah Alam."),
    ("ms", "Saya dah booking tiket wayang untuk malam Sabtu. Filem bermula 9:15."),
    ("ms", "Reminder: appointment doktor gigi hari Khamis 10 pagi di klinik biasa."),
    ("ms", "Harga rumah itu telah naik sedikit tahun ini, tetapi lokasinya masih strategik."),
    ("ms", "Kelas tuisyen matematik dibatalkan minggu ini kerana guru tidak sihat."),
    ("ms", "Boleh tolong belikan saya kopi di kedai bawah? Nanti saya bayar balik."),
    ("ms", "Program motivasi untuk pelajar tingkatan 5 akan diadakan hujung bulan ini."),
    # --- EN ---
    ("en", "Hey, are we still on for lunch tomorrow at the usual place?"),
    ("en", "The team meeting moved to 3pm tomorrow in room B."),
    ("en", "Thanks for the report — I'll review it and reply before Friday."),
    ("en", "Please bring your textbooks to class tomorrow; we start at 8am."),
    ("en", "Mom, I arrived safely at the hostel. Call me when you're free."),
    ("en", "Chocolate cake recipe: 200g flour, 2 eggs, bake at 180°C for 25 minutes."),
    ("en", "Futsal practice Friday 8pm at the school court. Bring water."),
    ("en", "The contract documents were sent to your office by registered post."),
    ("en", "The company family day will be held on 15 December at the lake garden."),
    ("en", "I booked movie tickets for Saturday night; the film starts at 9:15."),
    ("en", "Reminder: dentist appointment Thursday 10am at the usual clinic."),
    ("en", "House prices rose slightly this year, but the location is still great."),
    ("en", "Math tuition is cancelled this week because the tutor is unwell."),
    ("en", "Can you grab me a coffee from the shop downstairs? I'll pay you back."),
    ("en", "The motivational program for form 5 students is at the end of this month."),
]

# log corpora: (name, expected_rules) for regression
LOG_CORPUS = {
    "takeover": [
        ("brute_force.burst", "brute_force.takeover"),
        """timestamp,user,action,source_ip,resource,status
2026-12-01 09:00:00,alice,login,10.0.0.5,app,success
2026-12-01 09:05:00,alice,api_request,10.0.0.5,/x,success
2026-12-01 09:10:00,bob,login,10.0.0.6,app,success
2026-12-01 09:15:00,bob,api_request,10.0.0.6,/x,success
2026-12-01 09:20:00,alice,api_request,10.0.0.5,/x,success
2026-12-01 09:25:00,bob,api_request,10.0.0.6,/x,success
2026-12-01 09:30:00,alice,api_request,10.0.0.5,/x,success
2026-12-01 02:14:00,jdoe,login,203.0.113.9,app,failed
2026-12-01 02:15:00,jdoe,login,203.0.113.9,app,failed
2026-12-01 02:16:00,jdoe,login,203.0.113.9,app,failed
2026-12-01 02:17:00,jdoe,login,203.0.113.9,app,failed
2026-12-01 02:18:00,jdoe,login,203.0.113.9,app,failed
2026-12-01 02:19:00,jdoe,login,203.0.113.9,app,failed
2026-12-01 02:20:00,jdoe,login,203.0.113.9,app,success
2026-12-01 02:22:00,jdoe,sudo,203.0.113.9,/bin/sh,success
""",
    ],
    "clean": [
        (),
        """timestamp,user,action,source_ip,resource,status
2026-12-01 08:00:00,alice,login,10.0.0.5,app,success
2026-12-01 08:30:00,alice,api_request,10.0.0.5,/x,success
2026-12-01 09:00:00,bob,login,10.0.0.6,app,success
2026-12-01 09:30:00,bob,api_request,10.0.0.6,/x,success
2026-12-01 10:00:00,alice,api_request,10.0.0.5,/x,success
2026-12-01 10:30:00,bob,api_request,10.0.0.6,/x,success
2026-12-01 11:00:00,alice,logout,10.0.0.5,app,success
2026-12-01 11:30:00,bob,logout,10.0.0.6,app,success
2026-12-01 12:00:00,carol,login,10.0.0.7,app,success
2026-12-1-01 12:30:00,carol,api_request,10.0.0.7,/x,success
""",
    ],
}

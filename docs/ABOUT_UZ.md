# Plain Check nima?

Plain Check kod o'qiy olmaydigan tadqiqotchiga yordam beradi. Unga AI agent dastur yozib bergan, dastur ishlayapti, lekin natijasi to'g'rimi, bilmaydi.

Tadqiqotchi Excel'da oddiy jadval to'ldiradi: nima to'g'ri bo'lishi shart, har bir son qayerdan olingan va qaysi javoblar oldindan ma'lum. Masalan, darslikda "0,25 litr 5,30 M eritma uchun 77,4 g NaCl kerak" deb yozilgan.

Keyin Plain Check uchta ish qiladi:

1. Dasturni shu misollarda ishlatib, javoblarni solishtiradi.
2. Qaysi sonning manbasi yo'qligini yoki manbani hali hech kim ochib ko'rmaganini ko'rsatadi.
3. Dastur nusxasiga ataylab mayda xatolar kiritadi (plyus o'rniga minus, boshqa son, boshqa chegara) va jadval ularni sezadimi, tekshiradi. Sezmasa, qaysi misolni qo'shish kerakligini aytadi.

Natija bitta sahifa: nima tekshirildi, nima tekshirilmadi, nimani mutaxassis ko'rishi kerak. "Dastur to'g'ri" degan gap unda hech qachon yozilmaydi.

## Sinovda nima chiqdi

Bitta sinovda uch kichik dasturga natijani o'zgartiradigan 241 ta xato kiritildi. Dasturlarning o'z testlari 182 tasini, jadval 198 tasini sezdi. Jadval sezgan 38 ta xatoni testlar o'tkazib yuborgan. Ikkalasi birga 220 tasini sezdi, 21 tasi umuman sezilmadi.

## Nimani bilib turish kerak

- Xato kiritib tekshirish usuli yangi emas, dasturchilar uchun tayyor vositalar bor. Bizdagi farq: jadval, manbalar va oddiy tildagi hisobot bir joyda.
- Misollarni, testlarni va jadvalni bitta AI agent yozgan. Shuning uchun raqamlar faqat dastlabki dalil. Haqiqiy foydalanuvchi hali yo'q.
- Hozircha faqat Python dasturlari bilan ishlaydi, JavaScript bilan hali ishlamaydi.

Namuna hisobotni ko'rish uchun shu papkadagi `sample_report.html` faylini brauzerda oching.

# 🎶 Telegram Musiqa, Krug & Golos Bot

Qo'shiq nomi yoki bir-ikki kuplet/matn orqali musiqa topuvchi, **majburiy obuna** tekshiruviga ega, shuningdek audio va videolarni **Krug** (dumaloq video) hamda **Golos** (ovozli xabar) formatiga o'tkazuvchi Telegram bot.

## ✨ Imkoniyatlari

- **Qo'shiq qidirish:** Qo'shiq nomini yoki bir-ikki kuplet/so'zini yozing — bot topilgan qo'shiqlarni chiqaradi va MP3 formatda yuklab beradi.
- **Majburiy obuna:** `Rahmatov SHerzod Bunyodovich` kanali/guruhiga obuna bo'lmagan foydalanuvchilar botdan foydalana olmaydi.
- **Krug (dumaloq video):**
  - Qo'shiq yoki videoga reply qilib `kruk` / `krug` yozing, yoki `/krug` kamandasini bosing.
  - Yoki qo'shiq/video ostidagi **«🔵 Krug qilish»** tugmasini bosing.
  - Video avtomatik 1:1 kvadrat (480x480) dumaloq videoga aylanadi; audio esa chiroyli to'lqinli (waveform) dumaloq videoga aylanadi.
- **Golos (ovozli xabar):**
  - Qo'shiq yoki videoga reply qilib `goles` / `golos` yozing, yoki `/golos` kamandasini bosing.
  - Yoki **«🎤 Golos qilish»** tugmasini bosing — Telegram ovozli xabar (OGG Opus) ko'rinishida yuboriladi.

## ⚙️ O'rnatish va ishga tushirish

1. Kutubxonalarni o'rnating:
   ```bash
   pip install -r requirements.txt
   ```

2. `.env.example` faylidan nusxa olib `.env` yarating va to'ldiring:
   ```env
   BOT_TOKEN=123456:ABC-DEF...
   REQUIRED_CHANNEL=@kanal_username
   REQUIRED_CHANNEL_URL=https://t.me/kanal_username
   REQUIRED_CHANNEL_TITLE=Rahmatov SHerzod Bunyodovich
   ```
   > **Muhim eslatma (Telegram qoidasi):** Majburiy obuna ishlashi uchun `REQUIRED_CHANNEL` da kanal yoki guruh `@username` (yoki `-100...` ID) ko'rsatilishi va **bot o'sha kanal/guruhda admin bo'lishi shart**. Oddiy shaxsiy profilga (userga) Telegram API orqali obunani tekshirish imkonsiz.

3. Botni ishga tushiring:
   ```bash
   python main.py
   ```

## 🔗 GitHub ga ulash

Loyihada `.gitignore` va `.github/workflows/ci.yml` tayyor. GitHub repository ga ulash uchun (kompyuteringizda Git o'rnatilgan bo'lishi kerak):

```bash
git init
git add .
git commit -m "Initial commit: Telegram music, krug & golos bot"
git branch -M main
git remote add origin https://github.com/sherzotrahmatov171-lab/nike-music.git
git push -u origin main
```

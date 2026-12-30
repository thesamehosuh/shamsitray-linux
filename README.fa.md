<div dir="ltr" align="center">

[**English**](README.md) · [**نسخه ویندوز (مخزن اصلی)**](https://github.com/ShamsiTray/ShamsiTray)
</div>

<div align="center">
    <img src="assets/images/icons/logo.png" width="128px" height="128px"/>
</div>

<h1 align="center">
	ShamsiTray Linux
</h1>

<div align="center" dir="rtl">
نسخه لینوکس <b>ShamsiTray</b> — یک برنامه تقویم شمسی (جلالی) سبک برای توزیع‌ها و میزکارهای لینوکس (Wayland و X11) که روز جاری ماه را در ناحیه اعلان (System Tray) نمایش می‌دهد و در میزکارهای بدون ناحیه اعلان (مانند گنوم خام) به شکل پنجره مستقل اجرا می‌شود.
</div>

<br>

<blockquote dir="rtl">
اگر دنبال نسخه ویندوز هستید، از مخزن اصلی پروژه استفاده کنید: <a href="https://github.com/ShamsiTray/ShamsiTray"><b>ShamsiTray/ShamsiTray</b></a>.
این مخزن فورک و پورت اختصاصی لینوکس است.
</blockquote>

## 🖼️ تصاویر
<div align="center">
  <p>
    <img src="assets/images/screenshots/tray-open.png" width="207" alt="پنجره تقویم" title="پنجره تقویم" />
    <img src="assets/images/screenshots/date-converter.png" width="271" alt="تبدیل تاریخ" title="تبدیل تاریخ" />
    <img src="assets/images/screenshots/event-manager.png" width="319" alt="مدیریت رویدادها" title="مدیریت رویدادها" />
  </p>
</div>

**[تصاویر بیشتر 📸](SCREENSHOTS.md)**

## ✨ قابلیت‌ها

<div dir="rtl">

* **ناحیه اعلان + حالت پنجره مستقل:** در میزکارهای دارای ناحیه اعلان (KDE Plasma، XFCE، Cinnamon، MATE، LXQt، Hyprland/Sway + Waybar و گنوم با افزونه AppIndicator) روز شمسی را در پنل نشان می‌دهد، و اگر ناحیه اعلان در دسترس نباشد (مثل گنوم بدون افزونه) به صورت خودکار با دکمه «منو» در حالت پنجره مستقل باز می‌شود.
* **پشتیبانی بومی از Wayland و X11:** جابجایی روان پنجره در Wayland، باز شدن هوشمند تقویم زیر پنل بالا یا بالای پنل پایین، و تشخیص زنده تم روشن/تاریک میزکار از طریق XDG Desktop Portal.
* **تبدیل تاریخ و فاصله دو تاریخ:** تبدیل بین تاریخ شمسی و میلادی و محاسبه دقیق فاصله دو تاریخ.
* **رویدادها و یادآوری‌ها:** افزودن رویداد یک‌باره، ماهانه یا سالانه با یادآور تا ۳۰ روز قبل و پخش صدای یادآوری از طریق PipeWire / PulseAudio / libcanberra.
* **مدیریت رویدادها و تعطیلات رسمی:** جستجو، فیلتر، ویرایش، درون‌ریزی و برون‌ریزی رویدادها و مشاهده تعطیلات رسمی ایران.
* **بیش از ۷۰ تم تاریک و روشن:** همراه با پیش‌نمایش زنده، علاقه‌مندی‌ها و پیروی خودکار از تم میزکار.
* **سازگار با استاندارد XDG:** ذخیره داده‌ها در `~/.local/share/shamsitray` و ثبت اجرای خودکار در `~/.config/autostart/shamsitray.desktop`.

</div>

## 📦 نصب در لینوکس

### نصب سریع (همه توزیع‌ها)

```bash
git clone https://github.com/thesamehosuh/shamsitray-linux.git
cd shamsitray-linux
./packaging/install.sh
```

برای حذف برنامه (داده‌های شما نگه داشته می‌شوند؛ برای حذف کامل `--purge` اضافه کنید):

```bash
./packaging/uninstall.sh
```

### نکات میزکارها (GNOME / KDE / Waybar)

<div dir="rtl">

* **گنوم (GNOME):** با نصب افزونه AppIndicator آیکون در نوار بالا ظاهر می‌شود. بدون آن، برنامه خودکار در حالت پنجره مستقل (`shamsitray --window`) با دکمه «منو» اجرا می‌شود.
* **پنل‌های سفارشی (Waybar / Polybar):** با متغیر محیطی `SHAMSITRAY_PANEL_THEME=light` یا `dark` می‌توانید رنگ آیکون عدد روز را با رنگ نوار خود هماهنگ کنید.
* **تغییر یا قطع صدای یادآوری:** با `SHAMSITRAY_REMINDER_SOUND=/path/to/sound.wav` یا `none` قابل تنظیم است.
* **Arch Linux:** فایل `packaging/arch/PKGBUILD` در مخزن موجود است.

</div>

## 📜 مجوز

این پروژه تحت مجوز [MIT](LICENSE) منتشر شده است. نسخه اصلی ویندوز: [ShamsiTray/ShamsiTray](https://github.com/ShamsiTray/ShamsiTray).

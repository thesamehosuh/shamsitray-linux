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
نسخه لینوکس <b>ShamsiTray</b>، یک برنامه تقویم شمسی (جلالی) سبک برای توزیع ها و میزکار های لینوکس (`Wayland` و `X11`) است. روز جاری ماه را در ناحیه اعلان نمایش میدهد و در محیط های بدون ناحیه اعلان به شکل یک پنجره مستقل اجرا میشود.
</div>

<br>

<blockquote dir="rtl">
اگر به دنبال نسخه ویندوز هستید، از مخزن اصلی پروژه استفاده کنید: <a href="https://github.com/ShamsiTray/ShamsiTray" dir="ltr"><b>ShamsiTray/ShamsiTray</b></a>.
این مخزن فورک و پورت اختصاصی لینوکس است.
</blockquote>

<div dir="rtl">

## تصاویر

</div>

<div align="center">
  <p>
    <img src="assets/images/screenshots/tray-open.png" width="207" alt="پنجره تقویم" title="پنجره تقویم" />
    <img src="assets/images/screenshots/date-converter.png" width="271" alt="تبدیل تاریخ" title="تبدیل تاریخ" />
    <img src="assets/images/screenshots/event-manager.png" width="319" alt="مدیریت رویداد ها" title="مدیریت رویداد ها" />
  </p>
</div>

<div align="center" dir="rtl">

**[تصاویر بیشتر](SCREENSHOTS.md)**

</div>

<div dir="rtl">

## قابلیت ها

* **ناحیه اعلان و حالت پنجره مستقل:** در میزکار های دارای ناحیه اعلان (`KDE Plasma`، `XFCE`، `Cinnamon`، `MATE`، `LXQt` و `Waybar` در `Hyprland` و `Sway`) به صورت بومی اجرا میشود. در `GNOME 45` تا `51` افزونه اختصاصی `shamsitray@thesamehosuh` را نصب میکند و در محیط های بدون ناحیه اعلان با دکمه «منو» در حالت پنجره مستقل باز میشود.
* **پشتیبانی از `Wayland` و `X11`:** تقویم را هوشمندانه کنار پنل بالا، پایین، چپ یا راست باز میکند و تم روشن یا تاریک میزکار را به صورت زنده از طریق `XDG Desktop Portal`، `gsettings` و `kdeglobals` تشخیص میدهد.
* **تبدیل تاریخ و فاصله دو تاریخ:** تاریخ های شمسی و میلادی را به هم تبدیل میکند و فاصله دقیق میان دو تاریخ را محاسبه میکند.
* **رویداد ها و یادآوری ها:** امکان ثبت رویداد های یک باره، ماهانه و سالانه با یادآور تا ۳۰ روز قبل و پخش صدای اعلان از طریق `PipeWire`، `PulseAudio` یا `libcanberra` را فراهم میکند.
* **مدیریت رویداد ها و تعطیلات رسمی:** امکان جستجو، فیلتر، ویرایش، درون ریزی و برون ریزی رویداد ها را دارد و تعطیلات رسمی ایران را با به روزرسانی خودکار نمایش میدهد.
* **بیش از ۷۰ تم تاریک و روشن:** شامل پیش نمایش زنده، لیست علاقه مندی ها و حالت پیروی خودکار از تم سیستم است.
* **سازگار با استاندارد XDG:** داده ها را در `~/.local/share/shamsitray` ذخیره میکند، اجرای خودکار هنگام ورود را در `~/.config/autostart/shamsitray.desktop` ثبت میکند و پس از خواب سیستم یا تغییر ساعت با `systemd-logind` و بررسی تغییر زمان همگام میشود.

## نصب در لینوکس

### نصب تک خطی (همه توزیع ها)

این دستور آخرین نسخه را دریافت میکند، `SHA-256` آن را بررسی میکند و برنامه را نصب میکند:

</div>

```bash
curl -fsSL https://raw.githubusercontent.com/thesamehosuh/shamsitray-linux/main/packaging/bootstrap.sh | bash
```

<div dir="rtl">

همچنین میتوانید فایل نصب کننده تک فایلی `ShamsiTrayLinux-<version>-installer.sh` را از [صفحه انتشار ها](https://github.com/thesamehosuh/shamsitray-linux/releases) دانلود و اجرا کنید:

</div>

```bash
bash ShamsiTrayLinux-*-installer.sh
```

<div dir="rtl">

### نصب از سورس

برنامه به Python 3.12 یا بالاتر نیاز دارد. در صورت نصب بودن `PySide6` روی سیستم از همان نسخه استفاده میشود و در غیر این صورت وابستگی ها داخل یک `venv` جداگانه نصب میشوند:

</div>

```bash
git clone https://github.com/thesamehosuh/shamsitray-linux.git
cd shamsitray-linux
./packaging/install.sh
```

<div dir="rtl">

به روزرسانی درون برنامه ای (گزینه **بررسی بروزرسانی** در منو) بسته جدید را دریافت میکند، مقدار `SHA-256` آن را تایید میکند و پس از تایید شما نصب را در پس زمینه انجام میدهد.

برای حذف برنامه از دستور زیر استفاده کنید. داده ها و تنظیمات شما حفظ میشوند و برای حذف کامل باید فلگ `--purge` را اضافه کنید:

</div>

```bash
./packaging/uninstall.sh
```

<div dir="rtl">

### بسته های پیشنهادی توزیع ها (اختیاری)

نصب بسته های سیستمی باعث سرعت بیشتر نصب و هماهنگی بهتر با میزکار میشود:

* **توزیع های مبتنی بر `Arch Linux` (`Manjaro` و `EndeavourOS`):**
  میتوانید از [`packaging/arch/PKGBUILD`](packaging/arch/PKGBUILD) استفاده کنید یا بسته های زیر را نصب کنید:

</div>

```bash
sudo pacman -S python pyside6 python-jdatetime python-gobject
```

<div dir="rtl">

* **توزیع `Fedora`:**

</div>

```bash
sudo dnf install python3 python3-pyside6 python3-gobject
```

<div dir="rtl">

* **توزیع های مبتنی بر `Debian` و `Ubuntu` (`Mint` و `Pop!_OS`):**

</div>

```bash
sudo apt install python3-venv python3-gi libegl1 libgl1 libxkbcommon0 libxcb-cursor0 libdbus-1-3
```

<div dir="rtl">

* **توزیع `openSUSE`:**

</div>

```bash
sudo zypper install python3-pyside6 python3-gobject
```

<div dir="rtl">

## نکات میزکار ها

* **`GNOME` (نسخه 45 تا 51):** اسکریپت `install.sh` به طور خودکار افزونه اختصاصی `shamsitray@thesamehosuh` را نصب و فعال میکند. با کلیک چپ تقویم زیر آیکون باز میشود و با کلیک راست منوی وسط چین برنامه با فونت وزیرمتن نمایش داده میشود. در `GNOME Wayland` پس از اولین نصب یک بار خروج و ورود مجدد لازم است تا افزونه بارگذاری شود.
* **انتقال آیکون به وسط نوار بالا در `GNOME` (کنار ساعت):**

</div>

```bash
gsettings --schemadir ~/.local/share/gnome-shell/extensions/shamsitray@thesamehosuh/schemas set org.gnome.shell.extensions.shamsitray panel-position 'center'
```

<div dir="rtl">

* **`KDE Plasma`، `XFCE`، `Cinnamon`، `MATE`، `LXQt` و `Waybar`:** برنامه از یک سرویس بومی `StatusNotifierItem` استفاده میکند. کلیک چپ تقویم را کنار پنل (بالا، پایین، چپ یا راست) باز میکند و کلیک راست منوی اختصاصی برنامه را نمایش میدهد.
* **تنظیم رنگ آیکون برای پنل های سفارشی:** با متغیر محیطی `SHAMSITRAY_PANEL_THEME=light` یا `SHAMSITRAY_PANEL_THEME=dark` میتوانید کنتراست عدد روز را با رنگ پنل هماهنگ کنید.
* **تغییر یا قطع صدای یادآوری:** با `SHAMSITRAY_REMINDER_SOUND=/path/to/sound.oga` صدای دلخواه انتخاب کنید یا با مقدار `none` آن را بی صدا کنید.

### گزینه های خط فرمان (CLI)

* `shamsitray`: اجرای عادی برنامه (یا باز کردن تقویم در صورت فعال بودن برنامه)
* `shamsitray --show`: اجرا در ناحیه اعلان همراه با نمایش فوری پنجره تقویم
* `shamsitray --window`: اجرا در حالت پنجره مستقل
* `shamsitray --self-check`: بررسی سلامت فایل ها، فونت ها و تنظیمات بدون باز کردن رابط گرافیکی
* `shamsitray --version`: نمایش نسخه برنامه

## نکات کاربردی

* با کلیک چپ روی آیکون روز (یا اجرای دوباره `shamsitray`) تقویم باز یا بسته میشود.
* با کلیک راست روی آیکون (یا دکمه **منو** در حالت پنجره مستقل) به تبدیل تاریخ، فاصله دو تاریخ، مدیریت رویداد ها، تعطیلات، تم ها، اجرای خودکار، همیشه در بالا، صدای یادآوری، بررسی به روزرسانی، راهنما و خروج دسترسی دارید.
* با کلیک راست روی هر روز در تقویم میتوانید رویداد ثبت یا ویرایش کنید، تاریخ را کپی کنید یا فاصله آن تا امروز را ببینید.
* با کلیک راست روی عنوان ماه و سال (یا کلید ترکیبی `Ctrl+G`) به تاریخ دلخواه بروید.
* کلید `F1` در هر پنجره راهنمای فارسی برنامه را باز میکند.

## منابع و مجوز

* نسخه اصلی ویندوز: [**ShamsiTray/ShamsiTray**](https://github.com/ShamsiTray/ShamsiTray) (تحت مجوز MIT)
* این پروژه نیز تحت مجوز [MIT](LICENSE) منتشر شده است.

</div>

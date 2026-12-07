# 🔧 الصيانة تك | Al-Siyana Tech

نظام ويب عربي (RTL) لإدارة ورشة صيانة أجهزة: تسجيل العملاء والأجهزة وطلبات الإصلاح، متابعة حالة كل طلب، فواتير جاهزة للطباعة، تنبيهات فورية للمدير، ومساعد ذكي يعمل بالذكاء الاصطناعي.

An Arabic (RTL) web app for running a device-repair shop: register customers and devices, track repair tickets, print invoices, get live admin notifications, and chat with a built-in AI assistant.

## 🔗 العرض المباشر | Live Demo

**https://bencode.pythonanywhere.com**

| الحساب / Account | اسم المستخدم / Username | كلمة المرور / Password |
|---|---|---|
| زائر تجريبي (للاطلاع فقط) / Demo visitor (read-only) | `new` | `user1234` |

حساب الزائر للاطلاع فقط حتى يستكشف أصحاب العمل النظام بأمان دون تغيير بيانات العرض.
The visitor account is read-only so employers can explore the system safely.

## 📸 لقطات | Screenshots

| الرئيسية (كمبيوتر) | الرئيسية (جوال) |
|:---:|:---:|
| ![الرئيسية على الكمبيوتر](screenshots/home-desktop.png) | ![الرئيسية على الجوال](screenshots/home-mobile.png) |

| تسجيل الدخول (كمبيوتر) | تسجيل الدخول (جوال) |
|:---:|:---:|
| ![تسجيل الدخول على الكمبيوتر](screenshots/login-desktop.png) | ![تسجيل الدخول على الجوال](screenshots/login-mobile.png) |

| فاتورة جاهزة للطباعة |
|:---:|
| ![فاتورة](screenshots/invoice-desktop.png) |

## ✨ المميزات | Features

### بالعربي

- 📋 لوحة طلبات الصيانة: إضافة وتعديل وحذف وتغيير حالة كل طلب
- 👥 إدارة العملاء والأجهزة وربطها بالطلبات
- 🧾 فاتورة نهائية لكل طلب بتصميم جاهز للطباعة
- 🔔 تنبيهات فورية للمدير (جرس + عداد): طلب جديد، جاهز للتسليم، وبدون تحديث منذ ٣ أيام
- 🤖 مساعدان بالذكاء الاصطناعي (Google Gemini): شات خاص للمدير وشات عام يشرح النظام للزوار
- 🛡️ حساب زائر محمي: استعراض كامل للاطلاع فقط دون تعديل بيانات العرض
- 📱 تصميم عربي RTL متجاوب يعمل على الجوال والكمبيوتر
- 🔐 تسجيل دخول وصلاحيات (مدير / زائر)

### In English

- 📋 Repair-ticket board: add, edit, delete and update the status of every ticket
- 👥 Customer and device management linked to tickets
- 🧾 A printable final invoice for every ticket
- 🔔 Live admin notifications (bell + badge): new tickets, ready-for-pickup, and stale tickets
- 🤖 Two AI assistants (Google Gemini): a private admin chat and a public visitor chat
- 🛡️ Protected read-only visitor account for safe demos
- 📱 Fully responsive Arabic RTL design for phones and desktops
- 🔐 Login with admin and visitor roles

## 🛠️ التقنيات | Tech Stack

- **Backend:** Python 3 + Django
- **Database:** SQLite
- **Frontend:** HTML + CSS + JavaScript (بدون إطار عمل / no JS framework)
- **AI:** Google Gemini API
- **Hosting:** PythonAnywhere

## 🚀 التشغيل محليًا | Run Locally

```bash
pip install django
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

ثم افتح `http://127.0.0.1:8000/` | then open `http://127.0.0.1:8000/`

لتفعيل شات الذكاء الاصطناعي ضع مفتاح Gemini في متغير البيئة `GEMINI_API_KEY` (لا يُكتب المفتاح في الكود إطلاقًا).
To enable the AI chat, set your Gemini key in the `GEMINI_API_KEY` environment variable (the key never goes into code).
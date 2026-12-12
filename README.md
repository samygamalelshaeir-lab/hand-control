# Hand Control

أنا سامي، طالب علوم حاسب. البرنامج ده بيخلي الكاميرا تشوف إيدك وتحوّل حركتها لماوس
وكيبورد، فتقدر تتحكم في اللاب من غير ما تلمسه.

مجاني ومفتوح المصدر (MIT)، مفيش API مدفوع، ومفيش حساب ولا تسجيل. شغّال على ويندوز،
وبايثون 3.9 لـ 3.12 على ماك ولينكس كمان.

## ليه عملته

كنت عايز أعرف الكاميرا تقدر تفهم إيد الإنسان قد إيه من غير أي جهاز زيادة. الفكرة بدأت
بتجربة صغيرة على MediaPipe، وبعدين بقيت تطبيق كامل: عشرين حركة، وإعدادات من ملف،
ونافذة بتوريك إيدك وهي شغالة.

ولأني بستخدمه بنفسي، عملته يفتح على طول: من غير نت، من غير حساب، ومن غير أي خطوات
إعداد.

![نافذة البرنامج](docs/shots/hand-control.png)

الكلام على الشاشة إنجليزي قصير، لأن OpenCV مبيعرفش يرسم حروف عربية. الرسائل في
الكونسول عربي وإنجليزي (بتظبطها من `language` في الإعدادات).

## الحركات (20 حركة)

| الحركة | اللي بتعمله |
|---|---|
| 🖐 كف مفتوح | تحريك المؤشر (المؤشر بيمشي مع إيدك) |
| ✊ قبضة | كليك شمال |
| ✌️ صبعين (سبابة ووسطى) | كليك يمين |
| 🤟 تلات صوابع | دبل كليك |
| 🤏 قرصة (إبهام + سبابة) | امسك واسحب، ولما تسيب القرصة تفصل (سحب وإفلات) |
| ☝️ صبع واحد لفوق | سكرول فوق (بيكرر طول ما إنت ماسك) |
| ☝️ صبع واحد لتحت | سكرول تحت |
| ☝️ صبع واحد لليمين | سهم يمين |
| ☝️ صبع واحد للشمال | سهم شمال |
| ☝️☝️☝️ تلات صوابع للشمال | رجوع (alt+left) |
| ☝️☝️☝️ تلات صوابع لليمين | تقدّم (alt+right) |
| 🖖 أربع صوابع والإبهام مطوي جوه الكف | تبديل النوافذ (alt+tab) |
| 👍 إبهام لفوق | صوت أعلى |
| 👎 إبهام لتحت | صوت أوطى |
| 🤙 إبهام لليمين | المقطع اللي بعده |
| 🤙 إبهام للشمال | المقطع اللي قبله |
| 🤘 سبابة + خنصر | تشغيل / إيقاف (play / pause) |
| 🤫 خنصر بس | كتم الصوت (mute) |
| 👆+👍 شكل L والإبهام لفوق | تكبير (zoom in) |
| 👆+👎 شكل L والإبهام لتحت | تصغير (zoom out) |

الحركة لازم تفضل ثابتة كام فريم قبل ما تتنفذ، والحركة الواحدة بتتنفذ مرة واحدة بس مهما
فضلت ماسكها. لو عايز تكررها، غيّر وضع إيدك وارجع لها تاني.

الكف المفتوح والإبهام مطوي جوه (أربع صوابع) = تبديل نوافذ، عشان كده سيب الإبهام بره لما
تيجي تحرك المؤشر.

القبضة كليك شمال مهما كان الإبهام فين: جنب الصوابع أو مطوي جوه الكف.
إنما لو الإبهام مفرود لبره وبعيد عن الصوابع، دي حركة إبهام (صوت أو مقطع) مش كليك.

## المفاتيح في نافذة الكاميرا

| المفتاح | الوظيفة |
|---|---|
| `مسافة` | إيقاف / تشغيل التحكم (الإيد بتتجاهل خالص) |
| `g` | إظهار / إخفاء كارت الحركات |
| `h` | إخفاء الشاشة (HUD) |
| `r` | إعادة تحميل ملف الإعدادات |
| `q` | خروج |

الكارت اللي فيه كل الحركات بيظهر لوحده أول 8 ثواني، فمش محتاج تحفظ حاجة قبل ما تبدأ.

## التحميل

1. افتح صفحة التنزيل: <https://github.com/samygamalelshaeir-lab/hand-control/releases/latest>
2. نزّل `HandControl.exe` من خانة Assets.
3. دوس عليه مرتين. أول تشغيل بياخد من 10 لـ 30 ثانية.

> **قبل ما تشغّله:** الملف مش موقّع رقميًا، فـ SmartScreen ممكن يقول "Windows protected
> your PC": دوس **More info** وبعدين **Run anyway**. على أجهزة فيها Smart App Control
> شغال، ويندوز ممكن يمنعه خالص من غير زرار "Run anyway". متغيّرش إعدادات حماية جهازك
> عشان تشغّل برنامج من حد مش عارفه.

لو واجهت مشكلة أو عندك اقتراح بخصوص HandControl، [ابعته من هنا](https://docs.google.com/forms/d/e/1FAIpQLSf7bWw6qCifxYrxS0K8TeBLzXC0WVGrAMlNnhzqg4tCthkkvA/viewform?usp=header).

### التحقق من الملف (SHA-256)

بصمة ملف `HandControl.exe` في النسخة v1.1 (كودها 2.0.0):

```
bff661f2c7392c0cb5957aa80a01e8cd35a0d58aad88d0673ec0d2d12184cfb3
```

في PowerShell:

```
Get-FileHash .\HandControl.exe -Algorithm SHA256
```

لازم تطلع نفس البصمة بالحرف.

## الحدود، بصراحة

- **الإضاءة والإيد قريبة**: الحركة مش بتتنفذ لو الإيد بعيدة عن الكاميرا أو الأوضة ضلمة.
- **الحركة الواحدة بتتنفذ مرة واحدة** لحد ما تغيّر وضع إيدك، وده مقصود عشان ميعملش
  كليك مية مرة بالغلط.
- **القرصة هي اللي بتمسك وتسيب**، ولو الإبهام مطوي جوه الكف وانت بتحرك المؤشر، البرنامج
  ممكن يحسبها تبديل نوافذ.
- **حركات الإبهام محتاجة الإبهام مفرود**: لو الإبهام لازق في الصوابع، مش هتتعرف كصوت
  أو مقطع. فرّد الإبهام لبره وبعيد عن إيدك وانت عامل الحركة.
- **البرنامج بيحرك الماوس والكيبورد فعلاً**، فخلي بالك وانت بتجربه أول مرة، ومسافة
  الإيقاف (`مسافة`) في متناولك.
- **الملف كبير** (حوالي 231 ميجا) لأن MediaPipe كلها جواه، ومحتاج ويندوز 10 أو 11،
  وبايثون 3.12 أو أقل لو هتشغّله من السورس (مش 3.13).
- **الشاشة إنجليزي**: الأسماء اللي بتظهر جوه النافذة إنجليزي قصير، والعربي في الكونسول
  بس، وده قيد في OpenCV نفسه مش اختيار.
- **كاميرا واحدة** في نفس الوقت، ومش بيستخدم شاشات لمس.

## ملف الإعدادات

أول تشغيل بيعمل ملف `hand_control_config.json` جنب البرنامج. تقدر تظبط منه كل حاجة من
غير ما تلمس الكود:

| الإعداد | المعنى |
|---|---|
| `camera_index` | رقم الكاميرا (0 أول كاميرا، 1 اللي بعدها) |
| `stable_frames` | كام فريم الحركة لازم تثبت قبل ما تتنفذ |
| `pinch_threshold` | قد إيه لازم الإبهام والسبابة يقربوا لبعض عشان تتحسب قرصة |
| `point_min_length` | طول الصبع اللي يتعبر إشارة |
| `thumb_out_ratio` | الإبهام لازم يبعد عن الكف قد إيه (بالنسبة لمسافة الصوابع) عشان يتعبر حركة إبهام مش قبضة |
| `mouse_margin` | نسبة من حدود الكاميرا بتتجاهل، عشان المؤشر يوصل لطرف الشاشة |
| `mouse_smoothing` | من 0 لـ 1: أعلى = المؤشر يتبع الإيد أسرع |
| `drag_smoothing` | نفس الحاجة وقت السحب |
| `mouse_sensitivity` | أكبر من 1 = حركة الإيد الصغيرة تغطي الشاشة كلها |
| `cooldown_seconds` | أقل وقت بين تنفيذين لنفس الحركة |
| `scroll_interval` / `scroll_step` | سرعة السكرول وقد إيه كل خطوة |
| `volume_interval` / `arrow_interval` / `zoom_interval` | سرعة التكرار لكل حركة |
| `shortcuts` | الاختصارات نفسها (`back`, `forward`, `alt_tab`, `zoom_in`, `zoom_out`) |
| `hud`, `show_fps`, `help_seconds` | شكل الشاشة |
| `hotkeys` | مفاتيح التحكم (`toggle`, `quit`, `hud`, `reload`, `help`) |
| `language` | `ar` أو `en` أو `both` لرسائل الكونسول |

لو الملف فيه غلط، البرنامج بيشتغل بالإعدادات الافتراضية وبيقولك في الكونسول.

## التشغيل من السورس

```bash
git clone https://github.com/samygamalelshaeir-lab/hand-control.git
cd hand-control
pip install -r requirements.txt
python hand_control.py
```

`python hand_control.py --list-gestures` بيطبع جدول الحركات في الكونسول.

## الاختبارات

كل الحركات بتتختبر من غير كاميرا: الكاميرا و MediaPipe و pyautogui بيتستبدلوا بمدخلات
مكتوبة، لكن باقي الكود هو الكود الحقيقي.

```bash
pip install -r requirements-dev.txt
python tests/run_tests.py
```

فيه كمان اختبار من الآخر للآخر (`tests/test_app_loop.py`) بيشغّل `hand_control.main()`
نفسه ويتأكد إن كل حركة بتوصل للموس والكيبورد بالشكل الصح.

## فيديو الديمو

`demo/make_demo.py` بيسجّل فيديو للتطبيق وهو شغال. نفس الاختبارات: التطبيق الحقيقي،
وإدخال الإيد متحاكي.

```bash
python demo/make_demo.py --out demo/hand-control-demo.mp4
```

## بناء الـ exe

```bash
pip install pyinstaller
python -m PyInstaller --onefile --name HandControl --version-file version_info.txt \
    --collect-all mediapipe hand_control.py
```

النتيجة في `dist/HandControl.exe`. فيه GitHub Actions بيبني الـ exe ويرفعه على Releases
أوتوماتيك لما أدفع تاج زي `v2.1.0`، فمش محتاج ويندوز عشان تعمل نسخة. ملف
`version_info.txt` هو اللي بيحط رقم النسخة جوه الـ exe عشان ويندوز يعرضه في Properties.

## الخصوصية

- صورة الكاميرا مش بتتعرض ومش بتتسجل ومش بتترفع على أي سيرفر.
- مفيش نت مطلوب بعد التنزيل، ومفيش حساب ومفيش تتبّع.
- اللي بيتحفظ على جهازك: `hand_control_config.json` (إعداداتك)، وملف لوج لو البرنامج
  كتبه.

## مشاكل شائعة

| المشكلة | الحل |
|---|---|
| "مش لاقي الكاميرا" | اقفل زوم وأي تاب بيستخدم الكاميرا، أو غيّر `camera_index` في الإعدادات |
| الكاميرا فتحت بس مفيش صورة | نفس الحل: الكاميرا مستخدمة في برنامج تاني |
| `pip install` فشل | إنت على بايثون 3.13+؛ استخدم 3.12 |
| المؤشر بيرعش | قلّل `mouse_smoothing` لـ 0.2 أو 0.15 |
| المؤشر مش بيوصل لطرف الشاشة | قلّل `mouse_margin` لـ 0.1 |
| الحركة مش بتتنفذ | قرّب إيدك من الكاميرا أو زوّد الإضاءة، وبص على `pinch` في الشاشة |
| ويندوز منعه ومفيش زرار Run anyway | ده Smart App Control، ومفيش طريقة من جوه البرنامج تتحايل عليه |

## الترخيص

MIT (شوف `LICENSE`). جوه المشروع موديل MediaPipe Hands بترخيص Apache 2.0.

## إزاي تكلمني

أي سؤال أو مشكلة أو اقتراح: افتح Issue في المستودع ده، أو ابعتلي على جيت هاب
[@samygamalelshaeir-lab](https://github.com/samygamalelshaeir-lab) أو على
[LinkedIn](https://www.linkedin.com/in/samy-gamal-elshaeir-181b48357).

## عني

أنا سامي جمال، طالب علوم حاسب في جامعة الملك سلمان الدولية، سنة تالتة، متخرج 2028.
بابني تطبيقات صغيرة كاملة من أول الفكرة لحد النسخة اللي الناس تنزّلها، وبستخدم بايثون
و Flutter.

بدوّر على تدريب (internship) في Flutter أو الويب أو الأمن السيبراني، عن بعد أو في مصر.

---

## English

I am Samy Gamal, a computer science student at King Salman International University
(third year, graduating 2028). Hand Control turns hand gestures in front of a webcam
into real mouse and keyboard input: MediaPipe tracks 21 hand landmarks per frame,
OpenCV reads the camera, and pyautogui sends the clicks and key presses. Twenty
gestures, packaged as a single Windows exe. The on-screen labels are short English
words because OpenCV cannot draw Arabic letters; the console messages are Arabic and
English.

I built it because I wanted to see how far a plain laptop camera could go, and then
kept it because I use it myself.

**Honest limits:** it needs decent light and your hand fairly close to the camera, one
gesture fires once until you change your hand shape, and it really does move your
mouse, so keep the pause key handy. The exe is about 231 MB because MediaPipe travels
inside it. It is unsigned, so SmartScreen may warn and Smart App Control on Windows 11
may block it outright.

**Run it:** Python 3.9 to 3.12, `pip install -r requirements.txt`, then
`python hand_control.py`. Download page:
<https://github.com/samygamalelshaeir-lab/hand-control/releases/latest>

[Report a problem or suggest an improvement for HandControl](https://docs.google.com/forms/d/e/1FAIpQLSf7bWw6qCifxYrxS0K8TeBLzXC0WVGrAMlNnhzqg4tCthkkvA/viewform?usp=header).

**Contact:** open an issue here, or reach me on GitHub at
[@samygamalelshaeir-lab](https://github.com/samygamalelshaeir-lab). I am looking for an
internship in Flutter, web or security, remote or in Egypt.

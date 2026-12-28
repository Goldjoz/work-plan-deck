# מבנה plan.json

קובץ אחד מתאר את כל המצגת. המנוע מטפל בעיצוב, בגדלים, בניווט, בחיפוש, בטלפון ובהדפסה. כאן כותבים רק תוכן.

תוכן: [שלד](#שלד) · [meta](#meta) · [timeline](#timeline) · [topics](#topics) · [chapters](#chapters) · [סוגי שקפים](#סוגי-שקפים) · [סגנון](#סגנון) · [אייקונים](#אייקונים)

## שלד
```json
{
  "meta": {"title": "ת״ע 2030", "subtitle": "שם הגוף", "org": "", "date": "", "year": "2030"},
  "timeline": {"periods": ["רבעון א׳", "רבעון ב׳", "רבעון ג׳", "רבעון ד׳"]},
  "topics": [{"id": "fleet", "name": "צי הרכב", "icon": "truck"}],
  "chapters": [{"title": "תוכנית העבודה", "slides": [
    {"type": "list", "topic": "fleet", "title": "צי הרכב", "items": ["החלפת 18 רכבים"]}
  ]}]
}
```
דוגמאות מלאות: `examples/education.json` (רבעונים, מאמצים, כל סוגי השקפים), `examples/logistics-monthly.json` (חודשים, בלי מאמצים).

## meta
| שדה | מה זה | ברירת מחדל |
|---|---|---|
| `title`, `subtitle`, `org`, `date`, `year` | השער. `year` משמש בכיתוב "סוף 2030" | |
| `topicWord`, `topicPlural` | איך הגוף קורא לנושאים שלו: "מאמץ"/"המאמצים", "קו פעולה"/"קווי הפעולה" | "נושא" / "הנושאים" |
| `theme` | `stage`, `light`, `olive`, `graphite` | `stage` |
| `symbol` | הצורה בשער ובפתיחים: `star`, `bars`, `logo` (רק סמלי היחידה), `none` | `star` |
| `logos` | עד שלושה: `[{"src": "logo.png", "round": true}]`. נתיב יחסי ל-plan.json | אין |
| `details` | `open`: הפירוט כתוב תמיד. `click`: רק כותרות, והפירוט נפתח בלחיצה | `open` |
| `topicDividers` | שקף פתיח לכל נושא שיש לו יותר משקף אחד | `true` |
| `toc`, `closing` | תוכן עניינים; שקפי סיום | `true` |
| `closingSlides` | שמות שקפי הסיום | `["התייחסויות","סיכום"]` |
| `thanks`, `nav` | הכיתוב בשקף האחרון; סרגל המיקום מימין | "תודה", `true` |

ליד `meta` אפשר לשים `brand` עם צבעי היחידה, ראו [סגנון](#סגנון).

## timeline
`periods`: מהמוקדם למאוחר. מחרוזת, או `{"name": "רבעון ד׳ 29", "short": "ד׳ 29", "pre": true}`. `pre` = לפני שנת העבודה, מוצג באפור. 3 עד 12 תקופות.
`tail`: כותרת לעמודה שאחרי הסוף, למשל "2031". `end`: הכיתוב על קו הסוף.
שקף גאנט יכול לדרוס את `periods` ואת `tail` (גם `"tail": null`).

## topics
`{"id", "name", "short", "icon", "subtitle", "tier"}`. `short` לסרגל הצר. `tier` (0–3) קובע את צבע הפתיח לפי עדיפות.
שקף שייך לנושא דרך `"topic": "id"`. שקפים של אותו נושא צריכים להיות ברצף. סדר הנושאים הוא סדר השקפים.

## chapters
`{"title", "short", "subtitle", "divider": false, "slides": [...]}`. לכל פרק נוצר שקף פתיח, אלא אם `divider` הוא `false` או שיש פרק אחד.

## סוגי שקפים
שדות שמתחילים ב-`_` (כמו `_src`, `_todo` מהטיוטה) לא מוצגים.

שדות משותפים: `type`, `title` (חובה), `sub`, `icon`, `topic`, `id` (כדי לקשר אליו), `hidden: true` (לא מוצג ברצף, נפתח מהלשוניות, מקישור או לפי מספר), `tab` (שם הלשונית בתחתית).

### list: יעדים, הישגים, משפיעים
```json
{"type":"list","title":"…","aim":"משפט המטרה, בפאנל צד","aimExtra":{"h":"…","d":"…"},"banner":"הישגים נדרשים",
 "items":["רק כותרת",{"h":"כותרת","d":"פירוט","icon":"world","num":1,"owner":"אחראי","flag":"red","go":"id"}],
 "note":"הערה בתחתית","inline":true}
```
`flag:"red"` צובע את הפירוט באדום. `inline` כותב "כותרת – פירוט" בשורה אחת. עד 10 פריטים. רשימה קצרה בלי `aim` מקבלת לבד פאנל צד. כדאי שלכל פריט יהיה `icon` או `num`.

### tabs: אותו מבנה לכמה נושאים, עם תפריט צד
`"tabs":[{"name":"…","icon":"…","items":[כמו ב-list]}]`. "הבא" עובר בין הלשוניות. עד 14.

### gantt
```json
{"type":"gantt","title":"…","groups":[{"name":"נושא מרכזי","icon":"…","rows":[
   [{"t":"אפיון","from":1,"to":2},{"t":"פיתוח","from":3,"to":4,"open":true,"mark":"✓"}],
   {"desc":"הערך לשורה","bars":[{"t":"פיילוט","a":1.5,"b":3}]},
   {"desc":"ערך לכמה שורות","lanes":[[{"t":"…","from":1}],[{"t":"…","from":2}]]}]}],
 "metrics":[{"k":"דרישה (מש״ח)","v":"7.40","strong":true},{"k":"מקורות","v":"6.30","sep":true}],
 "sums":[{"k":"פרויקטים","v":"14"}],"legend":["✓ פעיל"],"note":"…"}
```
- `from`/`to`: מספר תקופה **מ-1**, כולל. `from:1,to:2` = מתחילת התקופה הראשונה עד סוף השנייה. אפשר גם שם תקופה. מספרים שלמים בלבד; לחצי תקופה משתמשים ב-`a`/`b`.
- `a`/`b`: מיקום מדויק **מ-0** כשפס מתחיל באמצע. `a:1.5` = אמצע התקופה השנייה.
- `open:true`: נמשך אחרי הסוף (חץ).
- `rows`: כל שורה היא רשימת פסים שלא חופפים. חופפים? שורה נוספת.
- `metrics`: פס מספרים בתחתית. `strong` מגדיל, `sep` מוסיף קו מפריד לפני.
- עד 20 שורות בשקף. מעבר לזה לחלק לשניים.

### table
```json
{"type":"table","title":"…","columns":["סעיף",{"h":"סכום","align":"center","w":20}],
 "rows":[["רכב",14.2],["מזון",{"v":9.8,"flag":"red","link":"id"}]],"total":["סה״כ",24],
 "chart":{"type":"bar","label":0,"series":[1,2],"title":"…"},"side":[כרטיסים],"note":"* …"}
```
העמודה הראשונה היא הימנית. `chart`: `bar` או `donut` (סדרה אחת), לפי מספרי עמודות מ-0. עד 25 שורות.

### cards: מספרים בולטים
`"cards":[{"h":"ימ״מ","big":"620 ימים","icon":"shield","items":["…",{"t":"פירוט","link":"id"},{"t":"מקור","v":"1.4"}],"text":"…","topic":"id"}]`. עד 8.

### tiers: מדרג עדיפויות, משמש גם מפה לניווט
`"mapLabel":"מפת הנושאים","tiers":[{"name":"עליון","items":[{"name":"…","d":"…" או ["…"],"topic":"id"}]}]`. עד 5 מדרגים. **זה גם לב הניווט**: ממנו נבנית מפה קטנה בתחתית כל שקף, ולחיצה על נושא נפתחת אל תוכו. לכן כדאי `topic` בכל פריט. בלי `d` השמות גדולים יותר.

### groups: עולם תוכן, גוף, פריט (כוח אדם, רכש)
`"worlds":[{"name":"הדרכה","icon":"…","groups":[{"name":"בסיס צפון","items":[{"h":"תפקיד","tag":"סוג התקן","d":"הצורך","count":2}]}]}],"totals":[{"k":"סה״כ","v":12}]`. הספירה לכל גוף ועולם אוטומטית. עד 4 עולמות.

### balance: שימושים מול מקורות
`"columns":[{"title":"שימושים","heads":["2030","2029"],"rows":[{"k":"קיום","v":["9.6","9.1"]}],"total":{"k":"סה״כ","v":["19.9","17.7"]}}],"note":"…"`.

בין שתי עמודות אפשר לכתוב הערה ליד שורה: `"links":[{"row":2,"t":"מותנה באישור"}]`.

### parts: סכום אחד שמתחלק לרכיבים ולנושאים
`"total":{"k":"סה״כ","v":"19.9","unit":"מש״ח"},"parts":[{"k":"קיום","v":"9.6"}],"rows":[{"name":"עליון","items":[{"name":"…","v":[1.1,5.1],"topic":"id"}]}]`. `v` לפי סדר `parts`. סכום לפריט מוצג רק אם כתוב: `"total":"6.2"`. המנוע לא מחשב אותו.

### scenarios: חלופות תקציב או תרחישים
```json
{"type":"scenarios","title":"חלופות תקציב","scenarios":[
  {"name":"חלופה א׳","sub":"עם מקור חיצוני","total":"19.9","parts":[{"k":"קיום","v":"9.6"},{"k":"חיצוני","v":"2.5"}],"text":"מה מקבלים","link":"id"},
  {"name":"חלופה ב׳","total":"17.4","parts":[{"k":"קיום","v":"9.6"}],"text":"על מה מוותרים"}],
 "strip":{"h":"מה תלוי במקור החיצוני:","items":[{"k":"אתר למידה","v":"1.5"}]}}
```
כל החלופות מצוירות באותו סרגל, ורכיב שחסר בחלופה מסומן "ללא". 2 עד 4 חלופות. כמה גרסאות של אותו תקציב הן תמיד `scenarios`, לא כמה טבלאות.

### image, plate
`{"type":"image","src":"map.png","caption":"…"}` למה שאי אפשר לבנות מחדש. `{"type":"plate","title":"…","sub":"…"}` שקף פתיח ידני.

## סגנון
`meta.theme` בוחר סגנון מוכן: `stage` (כחול וטורקיז, ברירת המחדל), `light` (רקע לבן), `olive` (זית וחול), `graphite` (אפור וכתום).

צבעי יחידה: `"brand"` בשורש הקובץ. מספיקים שני צבעים, והמנוע גוזר מהם את כל השאר ומתקן ניגודיות כך שהטקסט ייקרא:
```json
"brand": {"main": "#3A1D5C", "accent": "#F2B84B"}
```
`main`: הצבע הכהה (כותרות, שער, סרגל). `accent`: צבע ההדגשה. אפשר להוסיף `second` ו-`third` לצבעי הנושאים השני והשלישי. לשליטה מלאה אפשר לדרוס כל משתנה מ-`assets/src/themes.json` לפי שמו, למשל `"bg": "#FFFFFF"`.

צבעים מתוך מצגת לדוגמה: לדגום את צבע הרקע של הכותרת (`main`) ואת צבע הקווים או ההדגשות (`accent`).

## אייקונים
אם לא רושמים `icon`, המנוע בוחר לפי מילים בכותרת. השמות:
`access-point` `activity` `alert-triangle` `ambulance` `arrow-back-up` `arrows-right-left` `arrows-split2` `bolt` `book` `brand-whatsapp` `briefcase` `building-bank` `building-community` `building-fortress` `building-lighthouse` `bulb` `calculator` `calendar-event` `calendar-stats` `camera` `car` `cash` `certificate` `chart-bar` `chart-dots3` `chart-line` `check` `chevron-down` `chevron-left` `chevron-right` `clipboard-check` `clock` `cloud` `coin` `coins` `cpu` `database` `device-desktop-analytics` `device-mobile` `eye` `file-text` `fingerprint` `flag` `flag3` `focus-centered` `forms` `gavel` `gift` `headset` `heart-handshake` `home` `id` `info-circle` `layout-grid` `layout-list` `list-check` `list-details` `list-numbers` `lock` `map2` `map-pin` `maximize` `medal` `message2` `message-chatbot` `phone` `plane` `plug-connected` `printer` `receipt` `recycle` `refresh` `report-money` `report-search` `robot` `rocket` `route` `scale` `scan` `school` `search` `server` `share` `shield` `sitemap` `sparkles` `speakerphone` `stack2` `stethoscope` `target-arrow` `tool` `transfer` `trending-up` `truck` `urgent` `user` `user-check` `user-plus` `user-search` `users-group` `wallet` `world` `x` `zoom-in`

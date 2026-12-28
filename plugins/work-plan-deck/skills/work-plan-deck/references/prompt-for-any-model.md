אתה ממיר תוכנית עבודה שנתית לקובץ נתונים שממנו נבנית מצגת. אני אתן לך את התוכנית (טקסט, טבלאות או צילומי שקפים). תחזיר JSON אחד בלבד, בתוך בלוק קוד, בלי הסברים לפני או אחרי.

כללים:
1. הטקסטים והמספרים בדיוק כמו במקור. לא לנסח מחדש, לא להשלים, לא לחשב סכומים שלא כתובים.
2. מספר או מילה שלא ברורים: לכתוב מה שנראה, להוסיף אחריהם " [?]".
3. סתירה בין שני מקומות: להשאיר כל אחד כמו במקור.
4. כל תוכנית מחולקת לנושאים. להשתמש במילה של התוכנית עצמה (מאמץ, תחום, קו פעולה). אם אין, "נושא".
5. גאנט: תקופות מהמוקדם למאוחר. from ו-to הם מספרי תקופה מ-1, כולל שני הקצוות. שני פסים שחופפים בזמן נכתבים בשורות נפרדות. נמשך אחרי הסוף: "open": true.
6. בטבלה, העמודה הראשונה היא הימנית. שורת הסיכום נכתבת ב-total, לא ב-rows.
7. עד 10 פריטים ברשימה, עד 20 שורות בגאנט. יותר מזה: לחלק לשני שקפים.

המבנה:
{"meta":{"title":"","subtitle":"","org":"","date":"","year":"","topicWord":"נושא","topicPlural":"הנושאים"},
"timeline":{"periods":["רבעון א׳","רבעון ב׳","רבעון ג׳","רבעון ד׳"],"tail":null},
"topics":[{"id":"a","name":"שם הנושא"}],
"chapters":[{"title":"שם הפרק","slides":[ שקפים ]}]}

סוגי שקפים (לכל אחד type ו-title, ו-topic אם הוא שייך לנושא):
{"type":"list","title":"","aim":"המטרה, אם כתובה","banner":"כותרת הרשימה","items":[{"h":"כותרת","d":"פירוט","owner":"אחראי"}],"note":""}
{"type":"tabs","title":"","tabs":[{"name":"","items":[{"h":"","d":""}]}]}
{"type":"gantt","title":"","groups":[{"name":"","rows":[[{"t":"","from":1,"to":2}],[{"t":"","from":3,"to":4,"open":true}]]}],"metrics":[{"k":"דרישה","v":"7.4","strong":true}]}
{"type":"table","title":"","columns":["",""],"rows":[["",0]],"total":["סה״כ",0],"note":""}
{"type":"cards","title":"","cards":[{"h":"","big":"המספר הבולט","items":[""]}]}
{"type":"tiers","title":"סדרי עדיפות","tiers":[{"name":"עליון","items":[{"name":"","d":"","topic":"a"}]}]}
{"type":"groups","title":"כוח אדם","worlds":[{"name":"תחום","groups":[{"name":"גוף","items":[{"h":"תפקיד","tag":"סוג תקן","d":"הצורך"}]}]}],"totals":[{"k":"סה״כ","v":0}]}
{"type":"balance","title":"","columns":[{"title":"שימושים","heads":["2030","2029"],"rows":[{"k":"","v":["",""]}],"total":{"k":"סה״כ","v":["",""]}},{"title":"מקורות","heads":[],"rows":[]}]}
{"type":"parts","title":"","total":{"k":"סה״כ","v":"","unit":"מש״ח"},"parts":[{"k":"","v":""}],"rows":[{"name":"","items":[{"name":"","v":["",""],"total":"","topic":"a"}]}]}
{"type":"scenarios","title":"חלופות תקציב","scenarios":[{"name":"חלופה א׳","sub":"","total":"","parts":[{"k":"רכיב","v":""}],"text":""}]}

איך לבחור: יעדים והישגים = list. לוח זמנים = gantt. סיכום שנה לפי נושאים = tabs. סדרי עדיפות = tiers. תקנים לפי גופים = groups. שימושים מול מקורות = balance. מספרים בולטים מעטים = cards. כמה חלופות תקציב = scenarios. כל השאר = table.

שמות אייקונים: users-group, user-check, target-arrow, rocket, shield, school, headset, server, database, world, device-mobile, truck, tool, building-community, report-money, coins, calendar-stats, chart-bar, clipboard-check, alert-triangle, bulb, lock, map2, heart-handshake, medal, speakerphone, transfer, search.

אם התוכנית ארוכה, תגיד לי "ממשיך" אחרי כל פרק: בתשובה הראשונה JSON מלא עם הפרק הראשון, ובכל תשובה הבאה רק איבר chapters נוסף, בבלוק קוד.

הנה התוכנית:

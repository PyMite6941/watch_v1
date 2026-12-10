// Languages for the OLED screen (Settings › OLED language in Watch Studio).
//
// Watch Studio saves the chosen language's words on the watch in /oled/_lang.json,
// with the glyphs they need from GNU Unifont (app/unifont.bin), so the watch can
// draw them. The watch looks each English phrase up there (oled.h: oledTr, oledPrintf),
// so a key here must be exactly the English text the firmware uses.
//
// Keys:
//   d0-d6  Sunday..Saturday     s0-s6  short days (Sun..Sat)
//   m0-m11 January..December    n0-n11 short months (Jan..Dec)
//   @date        {date} field          default "{dy} {dd} {mon}"
//   @date_long   time screen's label   default "{day} {dd} {mon}"
//   @date_big    date screen, large    default "{dd} {mon}"
//   @date_small  date screen, small    default "{day} {year}"
//     date patterns may use {day} {dy} {dd} {mon} {month} {year}, in any order
//   anything else: an English phrase, or a printf format. A format's translation
//     must keep the same % conversions in the same order, or the watch uses English.
//   Lines from Studio's ready-made screens ("Step {step}", "What time is it?"...) are
//   translated when a ready-made screen is picked; the watch never sees those keys.
//
// To add a language: copy a block, translate, add it to OLED_LANGS. No firmware change.
"use strict";
window.OLED_LANGS = (() => {
  const days = (long, short) => Object.fromEntries([...long.map((v, i) => ["d" + i, v]), ...short.map((v, i) => ["s" + i, v])]);
  const months = (long, short) => Object.fromEntries([...long.map((v, i) => ["m" + i, v]), ...short.map((v, i) => ["n" + i, v])]);
  const L = {};

  L.en = { name: "English", w: {} };

  L.th = { name: "ไทย (Thai)", w: Object.assign(
    days(["วันอาทิตย์", "วันจันทร์", "วันอังคาร", "วันพุธ", "วันพฤหัสบดี", "วันศุกร์", "วันเสาร์"],
         ["อา.", "จ.", "อ.", "พ.", "พฤ.", "ศ.", "ส."]),
    months(["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"],
           ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]), {
    "Good morning": "สวัสดีตอนเช้า", "Good afternoon": "สวัสดีตอนบ่าย", "Good evening": "สวัสดีตอนเย็น",
    "Clear": "ฟ้าแจ่มใส", "Mostly clear": "ค่อนข้างแจ่มใส", "Partly cloudy": "มีเมฆบางส่วน", "Cloudy": "มีเมฆมาก",
    "Fog": "หมอก", "Drizzle": "ฝนปรอย", "Freezing rain": "ฝนเยือกแข็ง", "Rain": "ฝนตก", "Snow": "หิมะ",
    "Showers": "ฝนตกเป็นช่วง", "Thunderstorm": "พายุฝนฟ้าคะนอง", "Unknown": "ไม่ทราบ",
    "Time not set: hold SET to sync": "ยังไม่ได้ตั้งเวลา: กด SET ค้างเพื่อซิงค์",
    "Battery %.2f V": "แบตเตอรี่ %.2f V", "Battery %.2f V, charging": "แบตเตอรี่ %.2f V กำลังชาร์จ",
    "Stopwatch running": "กำลังจับเวลา", "Stopwatch": "นาฬิกาจับเวลา", "Timer running": "กำลังนับถอยหลัง",
    "Timer: press SET to start": "นับถอยหลัง: กด SET เพื่อเริ่ม", "Tally": "ตัวนับ", "Dice, %d sides": "ลูกเต๋า %d หน้า",
    "No more bells": "ไม่มีออดแล้ว", "Until the next bell": "อีกนานเท่าไรถึงออด", "Off": "ปิด",
    "Watch-to-watch is off": "การเชื่อมนาฬิกาปิดอยู่", "Watches nearby": "นาฬิกาใกล้เคียง",
    "No sensor on the socket": "ไม่มีเซนเซอร์ที่ช่องเสียบ", "%.1f°%c  %.0f%% humidity  %.0f hPa": "%.1f°%c  ความชื้น %.0f%%  %.0f hPa",
    "Tuner": "จูนเนอร์", "Play a note (A4 = %u Hz)": "เล่นโน้ตหนึ่งตัว (A4 = %u Hz)", "in tune": "เสียงตรง",
    "flat: tighten": "ต่ำไป: ขันให้ตึง", "sharp: loosen": "สูงไป: คลายลง", "Metronome on": "เมโทรนอมทำงาน",
    "Metronome: press SET": "เมโทรนอม: กด SET", "Weather": "อากาศ", "Set a place in Watch Studio": "ตั้งสถานที่ใน Watch Studio",
    "Hold SET to fetch the weather": "กด SET ค้างเพื่อดูอากาศ", "%s, high %d low %d, rain %u%%": "%s สูงสุด %d ต่ำสุด %d ฝน %u%%",
    "%s: step %u of %u": "%s: ขั้นที่ %u จาก %u", "Done": "เสร็จแล้ว", "%ld days": "%ld วัน", "Press SET": "กด SET",
    "Set": "ตั้งค่า", "SET changes, MODE moves on, hold MODE saves": "SET เปลี่ยน  MODE ถัดไป  กด MODE ค้างเพื่อบันทึก",
    "Step {step}": "ขั้นที่ {step}", "H{hi} L{lo}": "สูง {hi} ต่ำ {lo}", "H{hi} L{lo} Rain {rain}%": "สูง {hi} ต่ำ {lo} ฝน {rain}%",
    "BINARY TIME": "เวลาฐานสอง", "HRS": "ชม.", "MIN": "นาที", "What time is it?": "กี่โมงแล้ว?" }) };

  L.zh = { name: "中文 (Chinese, simplified)", w: Object.assign(
    days(["星期日", "星期一", "星期二", "星期三", "星期四", "星期五", "星期六"], ["周日", "周一", "周二", "周三", "周四", "周五", "周六"]),
    months(["一月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "十一月", "十二月"],
           ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"]), {
    "@date": "{mon}{dd}日 {dy}", "@date_long": "{mon}{dd}日 {day}", "@date_big": "{mon}{dd}日", "@date_small": "{year}年 {day}",
    "AM": "上午", "PM": "下午", "Good morning": "早上好", "Good afternoon": "下午好", "Good evening": "晚上好",
    "Clear": "晴", "Mostly clear": "大致晴朗", "Partly cloudy": "局部多云", "Cloudy": "阴", "Fog": "雾", "Drizzle": "毛毛雨",
    "Freezing rain": "冻雨", "Rain": "雨", "Snow": "雪", "Showers": "阵雨", "Thunderstorm": "雷雨", "Unknown": "未知",
    "Time not set: hold SET to sync": "时间未设置：长按 SET 同步", "Battery %.2f V": "电池 %.2f V", "Battery %.2f V, charging": "电池 %.2f V，充电中",
    "Stopwatch running": "秒表计时中", "Stopwatch": "秒表", "Timer running": "倒计时中", "Timer: press SET to start": "倒计时：按 SET 开始",
    "Tally": "计数器", "Dice, %d sides": "骰子，%d 面", "No more bells": "今天没有铃声了", "Until the next bell": "距下次铃声",
    "Off": "关", "Watch-to-watch is off": "手表互联已关闭", "Watches nearby": "附近的手表", "No sensor on the socket": "插座上没有传感器",
    "%.1f°%c  %.0f%% humidity  %.0f hPa": "%.1f°%c  湿度 %.0f%%  %.0f hPa", "Tuner": "调音器", "Play a note (A4 = %u Hz)": "请奏一个音 (A4 = %u Hz)",
    "in tune": "音准", "flat: tighten": "偏低：拧紧", "sharp: loosen": "偏高：放松", "Metronome on": "节拍器开", "Metronome: press SET": "节拍器：按 SET",
    "Weather": "天气", "Set a place in Watch Studio": "在 Watch Studio 设置地点", "Hold SET to fetch the weather": "长按 SET 获取天气",
    "%s, high %d low %d, rain %u%%": "%s，最高 %d 最低 %d，降雨 %u%%", "%s: step %u of %u": "%s：第 %u 步，共 %u 步", "Done": "完成",
    "%ld days": "%ld 天", "Press SET": "按 SET", "Set": "设置", "SET changes, MODE moves on, hold MODE saves": "SET 修改，MODE 下一项，长按 MODE 保存",
    "Step {step}": "第 {step} 步", "H{hi} L{lo}": "高 {hi} 低 {lo}", "H{hi} L{lo} Rain {rain}%": "高 {hi} 低 {lo} 雨 {rain}%",
    "BINARY TIME": "二进制时间", "HRS": "时", "MIN": "分", "What time is it?": "现在几点？" }) };

  L.ja = { name: "日本語 (Japanese)", w: Object.assign(
    days(["日曜日", "月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日"], ["日", "月", "火", "水", "木", "金", "土"]),
    months(["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
           ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"]), {
    "@date": "{mon}{dd}日({dy})", "@date_long": "{mon}{dd}日 {day}", "@date_big": "{mon}{dd}日", "@date_small": "{year}年 {day}",
    "AM": "午前", "PM": "午後", "Good morning": "おはようございます", "Good afternoon": "こんにちは", "Good evening": "こんばんは",
    "Clear": "快晴", "Mostly clear": "晴れ", "Partly cloudy": "晴れ時々曇り", "Cloudy": "曇り", "Fog": "霧", "Drizzle": "霧雨",
    "Freezing rain": "着氷性の雨", "Rain": "雨", "Snow": "雪", "Showers": "にわか雨", "Thunderstorm": "雷雨", "Unknown": "不明",
    "Time not set: hold SET to sync": "時刻未設定：SET長押しで同期", "Battery %.2f V": "電池 %.2f V", "Battery %.2f V, charging": "電池 %.2f V、充電中",
    "Stopwatch running": "ストップウォッチ計測中", "Stopwatch": "ストップウォッチ", "Timer running": "タイマー作動中",
    "Timer: press SET to start": "タイマー：SETで開始", "Tally": "カウンター", "Dice, %d sides": "サイコロ %d面",
    "No more bells": "今日のチャイムは終了", "Until the next bell": "次のチャイムまで", "Off": "オフ",
    "Watch-to-watch is off": "ウォッチ間通信はオフ", "Watches nearby": "近くのウォッチ", "No sensor on the socket": "センサーがありません",
    "%.1f°%c  %.0f%% humidity  %.0f hPa": "%.1f°%c  湿度 %.0f%%  %.0f hPa", "Tuner": "チューナー", "Play a note (A4 = %u Hz)": "音を出してください (A4 = %u Hz)",
    "in tune": "合っています", "flat: tighten": "低い：締める", "sharp: loosen": "高い：緩める", "Metronome on": "メトロノーム作動中",
    "Metronome: press SET": "メトロノーム：SETを押す", "Weather": "天気", "Set a place in Watch Studio": "Watch Studioで場所を設定",
    "Hold SET to fetch the weather": "SET長押しで天気を取得", "%s, high %d low %d, rain %u%%": "%s、最高 %d 最低 %d、降水 %u%%",
    "%s: step %u of %u": "%s：ステップ %u/%u", "Done": "完了", "%ld days": "%ld日", "Press SET": "SETを押す", "Set": "設定",
    "SET changes, MODE moves on, hold MODE saves": "SETで変更、MODEで次へ、MODE長押しで保存",
    "Step {step}": "ステップ {step}", "H{hi} L{lo}": "最高{hi} 最低{lo}", "H{hi} L{lo} Rain {rain}%": "最高{hi} 最低{lo} 降水{rain}%",
    "BINARY TIME": "2進数の時刻", "HRS": "時", "MIN": "分", "What time is it?": "今何時？" }) };

  L.ko = { name: "한국어 (Korean)", w: Object.assign(
    days(["일요일", "월요일", "화요일", "수요일", "목요일", "금요일", "토요일"], ["일", "월", "화", "수", "목", "금", "토"]),
    months(["1월", "2월", "3월", "4월", "5월", "6월", "7월", "8월", "9월", "10월", "11월", "12월"],
           ["1월", "2월", "3월", "4월", "5월", "6월", "7월", "8월", "9월", "10월", "11월", "12월"]), {
    "@date": "{mon} {dd}일 ({dy})", "@date_long": "{mon} {dd}일 {day}", "@date_big": "{mon} {dd}일", "@date_small": "{year}년 {day}",
    "AM": "오전", "PM": "오후", "Good morning": "좋은 아침", "Good afternoon": "좋은 오후", "Good evening": "좋은 저녁",
    "Clear": "맑음", "Mostly clear": "대체로 맑음", "Partly cloudy": "구름 조금", "Cloudy": "흐림", "Fog": "안개", "Drizzle": "이슬비",
    "Freezing rain": "어는 비", "Rain": "비", "Snow": "눈", "Showers": "소나기", "Thunderstorm": "뇌우", "Unknown": "알 수 없음",
    "Time not set: hold SET to sync": "시간 미설정: SET 길게 눌러 동기화", "Battery %.2f V": "배터리 %.2f V", "Battery %.2f V, charging": "배터리 %.2f V, 충전 중",
    "Stopwatch running": "스톱워치 작동 중", "Stopwatch": "스톱워치", "Timer running": "타이머 작동 중", "Timer: press SET to start": "타이머: SET 눌러 시작",
    "Tally": "카운터", "Dice, %d sides": "주사위 %d면", "No more bells": "남은 종 없음", "Until the next bell": "다음 종까지", "Off": "끔",
    "Watch-to-watch is off": "워치 간 연결 꺼짐", "Watches nearby": "근처 워치", "No sensor on the socket": "소켓에 센서 없음",
    "%.1f°%c  %.0f%% humidity  %.0f hPa": "%.1f°%c  습도 %.0f%%  %.0f hPa", "Tuner": "튜너", "Play a note (A4 = %u Hz)": "음을 내 보세요 (A4 = %u Hz)",
    "in tune": "음정 맞음", "flat: tighten": "낮음: 조이기", "sharp: loosen": "높음: 풀기", "Metronome on": "메트로놈 켜짐",
    "Metronome: press SET": "메트로놈: SET 누르기", "Weather": "날씨", "Set a place in Watch Studio": "Watch Studio에서 장소 설정",
    "Hold SET to fetch the weather": "SET 길게 눌러 날씨 받기", "%s, high %d low %d, rain %u%%": "%s, 최고 %d 최저 %d, 강수 %u%%",
    "%s: step %u of %u": "%s: 단계 %u/%u", "Done": "완료", "%ld days": "%ld일", "Press SET": "SET 누르기", "Set": "설정",
    "SET changes, MODE moves on, hold MODE saves": "SET 변경, MODE 다음, MODE 길게 눌러 저장",
    "Step {step}": "단계 {step}", "H{hi} L{lo}": "최고 {hi} 최저 {lo}", "H{hi} L{lo} Rain {rain}%": "최고 {hi} 최저 {lo} 비 {rain}%",
    "BINARY TIME": "이진수 시각", "HRS": "시", "MIN": "분", "What time is it?": "지금 몇 시?" }) };

  L.es = { name: "Español (Spanish)", w: Object.assign(
    days(["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"], ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"]),
    months(["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
           ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]), {
    "@date_small": "{day} {year}", "AM": "a. m.", "PM": "p. m.",
    "Good morning": "Buenos días", "Good afternoon": "Buenas tardes", "Good evening": "Buenas noches",
    "Clear": "Despejado", "Mostly clear": "Casi despejado", "Partly cloudy": "Parcialmente nublado", "Cloudy": "Nublado", "Fog": "Niebla",
    "Drizzle": "Llovizna", "Freezing rain": "Lluvia helada", "Rain": "Lluvia", "Snow": "Nieve", "Showers": "Chubascos", "Thunderstorm": "Tormenta",
    "Unknown": "Desconocido", "Time not set: hold SET to sync": "Hora sin ajustar: mantén SET para sincronizar",
    "Battery %.2f V": "Batería %.2f V", "Battery %.2f V, charging": "Batería %.2f V, cargando", "Stopwatch running": "Cronómetro en marcha",
    "Stopwatch": "Cronómetro", "Timer running": "Temporizador en marcha", "Timer: press SET to start": "Temporizador: pulsa SET",
    "Tally": "Contador", "Dice, %d sides": "Dado de %d caras", "No more bells": "No hay más timbres", "Until the next bell": "Hasta el próximo timbre",
    "Off": "Apagado", "Watch-to-watch is off": "Reloj a reloj apagado", "Watches nearby": "Relojes cerca", "No sensor on the socket": "No hay sensor en el conector",
    "%.1f°%c  %.0f%% humidity  %.0f hPa": "%.1f°%c  %.0f%% humedad  %.0f hPa", "Tuner": "Afinador", "Play a note (A4 = %u Hz)": "Toca una nota (A4 = %u Hz)",
    "in tune": "afinado", "flat: tighten": "bajo: tensa", "sharp: loosen": "alto: afloja", "Metronome on": "Metrónomo en marcha",
    "Metronome: press SET": "Metrónomo: pulsa SET", "Weather": "El tiempo", "Set a place in Watch Studio": "Elige un lugar en Watch Studio",
    "Hold SET to fetch the weather": "Mantén SET para ver el tiempo", "%s, high %d low %d, rain %u%%": "%s, máx %d mín %d, lluvia %u%%",
    "%s: step %u of %u": "%s: paso %u de %u", "Done": "Hecho", "%ld days": "%ld días", "Press SET": "Pulsa SET", "Set": "Ajustar",
    "SET changes, MODE moves on, hold MODE saves": "SET cambia, MODE avanza, mantén MODE para guardar",
    "Step {step}": "Paso {step}", "H{hi} L{lo}": "Máx {hi} Mín {lo}", "H{hi} L{lo} Rain {rain}%": "Máx {hi} Mín {lo} Lluvia {rain}%",
    "BINARY TIME": "HORA BINARIA", "HRS": "H", "MIN": "MIN", "What time is it?": "¿Qué hora es?" }) };

  L.fr = { name: "Français (French)", w: Object.assign(
    days(["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"], ["dim", "lun", "mar", "mer", "jeu", "ven", "sam"]),
    months(["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
           ["janv", "févr", "mars", "avr", "mai", "juin", "juil", "août", "sept", "oct", "nov", "déc"]), {
    "Good morning": "Bonjour", "Good afternoon": "Bon après-midi", "Good evening": "Bonsoir",
    "Clear": "Dégagé", "Mostly clear": "Plutôt dégagé", "Partly cloudy": "Partiellement nuageux", "Cloudy": "Nuageux", "Fog": "Brouillard",
    "Drizzle": "Bruine", "Freezing rain": "Pluie verglaçante", "Rain": "Pluie", "Snow": "Neige", "Showers": "Averses", "Thunderstorm": "Orage",
    "Unknown": "Inconnu", "Time not set: hold SET to sync": "Heure non réglée : maintenir SET pour synchroniser",
    "Battery %.2f V": "Batterie %.2f V", "Battery %.2f V, charging": "Batterie %.2f V, en charge", "Stopwatch running": "Chronomètre en marche",
    "Stopwatch": "Chronomètre", "Timer running": "Minuteur en marche", "Timer: press SET to start": "Minuteur : appuyer sur SET",
    "Tally": "Compteur", "Dice, %d sides": "Dé à %d faces", "No more bells": "Plus de sonnerie", "Until the next bell": "Avant la prochaine sonnerie",
    "Off": "Désactivé", "Watch-to-watch is off": "Montre à montre désactivé", "Watches nearby": "Montres à proximité", "No sensor on the socket": "Aucun capteur branché",
    "%.1f°%c  %.0f%% humidity  %.0f hPa": "%.1f°%c  %.0f%% humidité  %.0f hPa", "Tuner": "Accordeur", "Play a note (A4 = %u Hz)": "Jouez une note (A4 = %u Hz)",
    "in tune": "juste", "flat: tighten": "trop bas : tendre", "sharp: loosen": "trop haut : détendre", "Metronome on": "Métronome en marche",
    "Metronome: press SET": "Métronome : appuyer sur SET", "Weather": "Météo", "Set a place in Watch Studio": "Choisir un lieu dans Watch Studio",
    "Hold SET to fetch the weather": "Maintenir SET pour la météo", "%s, high %d low %d, rain %u%%": "%s, max %d min %d, pluie %u%%",
    "%s: step %u of %u": "%s : étape %u sur %u", "Done": "Terminé", "%ld days": "%ld jours", "Press SET": "Appuyer sur SET", "Set": "Réglage",
    "SET changes, MODE moves on, hold MODE saves": "SET modifie, MODE suivant, maintenir MODE enregistre",
    "Step {step}": "Étape {step}", "H{hi} L{lo}": "Max {hi} Min {lo}", "H{hi} L{lo} Rain {rain}%": "Max {hi} Min {lo} Pluie {rain}%",
    "BINARY TIME": "HEURE BINAIRE", "HRS": "H", "MIN": "MIN", "What time is it?": "Quelle heure est-il ?" }) };

  L.de = { name: "Deutsch (German)", w: Object.assign(
    days(["Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag"], ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"]),
    months(["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
           ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]), {
    "@date": "{dy} {dd}. {mon}", "@date_long": "{day} {dd}. {mon}", "@date_big": "{dd}. {mon}",
    "Good morning": "Guten Morgen", "Good afternoon": "Guten Tag", "Good evening": "Guten Abend",
    "Clear": "Klar", "Mostly clear": "Überwiegend klar", "Partly cloudy": "Teils bewölkt", "Cloudy": "Bewölkt", "Fog": "Nebel",
    "Drizzle": "Nieselregen", "Freezing rain": "Eisregen", "Rain": "Regen", "Snow": "Schnee", "Showers": "Schauer", "Thunderstorm": "Gewitter",
    "Unknown": "Unbekannt", "Time not set: hold SET to sync": "Zeit nicht gestellt: SET halten zum Abgleichen",
    "Battery %.2f V": "Akku %.2f V", "Battery %.2f V, charging": "Akku %.2f V, lädt", "Stopwatch running": "Stoppuhr läuft",
    "Stopwatch": "Stoppuhr", "Timer running": "Timer läuft", "Timer: press SET to start": "Timer: SET zum Starten",
    "Tally": "Zähler", "Dice, %d sides": "Würfel, %d Seiten", "No more bells": "Keine Klingel mehr", "Until the next bell": "Bis zur nächsten Klingel",
    "Off": "Aus", "Watch-to-watch is off": "Uhr-zu-Uhr ist aus", "Watches nearby": "Uhren in der Nähe", "No sensor on the socket": "Kein Sensor an der Buchse",
    "%.1f°%c  %.0f%% humidity  %.0f hPa": "%.1f°%c  %.0f%% Feuchte  %.0f hPa", "Tuner": "Stimmgerät", "Play a note (A4 = %u Hz)": "Spiel einen Ton (A4 = %u Hz)",
    "in tune": "gestimmt", "flat: tighten": "zu tief: spannen", "sharp: loosen": "zu hoch: lockern", "Metronome on": "Metronom läuft",
    "Metronome: press SET": "Metronom: SET drücken", "Weather": "Wetter", "Set a place in Watch Studio": "Ort in Watch Studio wählen",
    "Hold SET to fetch the weather": "SET halten für das Wetter", "%s, high %d low %d, rain %u%%": "%s, max %d min %d, Regen %u%%",
    "%s: step %u of %u": "%s: Schritt %u von %u", "Done": "Fertig", "%ld days": "%ld Tage", "Press SET": "SET drücken", "Set": "Stellen",
    "SET changes, MODE moves on, hold MODE saves": "SET ändert, MODE weiter, MODE halten speichert",
    "Step {step}": "Schritt {step}", "H{hi} L{lo}": "Max {hi} Min {lo}", "H{hi} L{lo} Rain {rain}%": "Max {hi} Min {lo} Regen {rain}%",
    "BINARY TIME": "BINÄRZEIT", "HRS": "STD", "MIN": "MIN", "What time is it?": "Wie spät ist es?" }) };

  L.vi = { name: "Tiếng Việt (Vietnamese)", w: Object.assign(
    days(["Chủ nhật", "Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy"], ["CN", "T2", "T3", "T4", "T5", "T6", "T7"]),
    months(["tháng 1", "tháng 2", "tháng 3", "tháng 4", "tháng 5", "tháng 6", "tháng 7", "tháng 8", "tháng 9", "tháng 10", "tháng 11", "tháng 12"],
           ["th1", "th2", "th3", "th4", "th5", "th6", "th7", "th8", "th9", "th10", "th11", "th12"]), {
    "AM": "SA", "PM": "CH", "Good morning": "Chào buổi sáng", "Good afternoon": "Chào buổi chiều", "Good evening": "Chào buổi tối",
    "Clear": "Trời quang", "Mostly clear": "Khá quang", "Partly cloudy": "Có mây rải rác", "Cloudy": "Nhiều mây", "Fog": "Sương mù",
    "Drizzle": "Mưa phùn", "Freezing rain": "Mưa băng", "Rain": "Mưa", "Snow": "Tuyết", "Showers": "Mưa rào", "Thunderstorm": "Dông",
    "Unknown": "Không rõ", "Time not set: hold SET to sync": "Chưa đặt giờ: giữ SET để đồng bộ",
    "Battery %.2f V": "Pin %.2f V", "Battery %.2f V, charging": "Pin %.2f V, đang sạc", "Stopwatch running": "Đang bấm giờ",
    "Stopwatch": "Bấm giờ", "Timer running": "Đang đếm ngược", "Timer: press SET to start": "Đếm ngược: nhấn SET để bắt đầu",
    "Tally": "Bộ đếm", "Dice, %d sides": "Xúc xắc %d mặt", "No more bells": "Hết chuông", "Until the next bell": "Đến chuông tiếp theo",
    "Off": "Tắt", "Watch-to-watch is off": "Kết nối đồng hồ đang tắt", "Watches nearby": "Đồng hồ gần đây", "No sensor on the socket": "Chưa cắm cảm biến",
    "%.1f°%c  %.0f%% humidity  %.0f hPa": "%.1f°%c  %.0f%% độ ẩm  %.0f hPa", "Tuner": "Chỉnh âm", "Play a note (A4 = %u Hz)": "Chơi một nốt (A4 = %u Hz)",
    "in tune": "đúng tông", "flat: tighten": "thấp: lên dây", "sharp: loosen": "cao: chùng dây", "Metronome on": "Máy đếm nhịp bật",
    "Metronome: press SET": "Máy đếm nhịp: nhấn SET", "Weather": "Thời tiết", "Set a place in Watch Studio": "Chọn nơi trong Watch Studio",
    "Hold SET to fetch the weather": "Giữ SET để xem thời tiết", "%s, high %d low %d, rain %u%%": "%s, cao %d thấp %d, mưa %u%%",
    "%s: step %u of %u": "%s: bước %u trên %u", "Done": "Xong", "%ld days": "%ld ngày", "Press SET": "Nhấn SET", "Set": "Đặt",
    "SET changes, MODE moves on, hold MODE saves": "SET đổi, MODE tiếp, giữ MODE để lưu",
    "Step {step}": "Bước {step}", "H{hi} L{lo}": "Cao {hi} Thấp {lo}", "H{hi} L{lo} Rain {rain}%": "Cao {hi} Thấp {lo} Mưa {rain}%",
    "BINARY TIME": "GIỜ NHỊ PHÂN", "HRS": "GIỜ", "MIN": "PHÚT", "What time is it?": "Mấy giờ rồi?" }) };

  return L;
})();

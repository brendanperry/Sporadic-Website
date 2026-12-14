/**
 * Fills in the "Today's global challenge" banner from the share Worker.
 *
 * The banner ships hidden and is only revealed once real data arrives, so every
 * failure path -- offline, CloudKit down, no challenge running, too few people
 * finished -- leaves the page exactly as it was served. Nothing here should
 * ever produce a spinner or a zero.
 *
 * The endpoint lives on the apex because that is where the Worker runs; the
 * page itself is served from www, so this is a cross-origin request.
 */
(function () {
  "use strict";

  var ENDPOINT = "https://sporadic.app/_stats/global-challenge";
  function localizedActivity(name) {
    var key = String(name || "").toLowerCase().replace(/[^a-z0-9 ]/g, " ").replace(/\s+/g, " ").trim();
    return (activityNames[language] && activityNames[language][key]) || name;
  }

  function localizedUnit(unit, amount) {
    if (amount === 1 && message.singles && message.singles[unit]) return message.singles[unit];
    return (message.units && message.units[unit]) || unit;
  }

  /** Matches HoldToCompleteButton.holdDuration, and the CSS fill transition. */
  var HOLD_MS = 1500;
  var pageLocale = document.documentElement.lang || "en";
  var language = pageLocale.split("-")[0];
  var messages = {
    en: { completed: "completed worldwide", for: "for", hour: "hr", minute: "m", second: "s", units: { reps: "reps", seconds: "seconds", minutes: "minutes", miles: "miles", laps: "laps", sets: "sets" }, singles: { reps: "rep", seconds: "second", minutes: "minute", miles: "mile", laps: "lap", sets: "set" } },
    es: { completed: "completados en todo el mundo", for: "durante", hour: "h", minute: "min", second: "s", units: { reps: "repeticiones", seconds: "segundos", minutes: "minutos", miles: "millas", laps: "vueltas", sets: "series" }, singles: { reps: "repetición", seconds: "segundo", minutes: "minuto", miles: "milla", laps: "vuelta", sets: "serie" } },
    fr: { completed: "réalisés dans le monde entier", for: "pendant", hour: "h", minute: "min", second: "s", units: { reps: "répétitions", seconds: "secondes", minutes: "minutes", miles: "miles", laps: "tours", sets: "séries" }, singles: { reps: "répétition", seconds: "seconde", minutes: "minute", miles: "mile", laps: "tour", sets: "série" } },
    ru: { completed: "выполнено во всём мире", for: "", hour: "ч", minute: "мин", second: "с", units: { reps: "повт.", seconds: "сек.", minutes: "мин.", miles: "миль", laps: "кругов", sets: "подходов" }, singles: { reps: "повт.", seconds: "сек.", minutes: "мин.", miles: "мили", laps: "круг", sets: "подход" } },
    ar: { completed: "تم إنجازها حول العالم", for: "لمدة", hour: "س", minute: "د", second: "ث", units: { reps: "تكرارات", seconds: "ثوانٍ", minutes: "دقائق", miles: "أميال", laps: "لفات", sets: "مجموعات" }, singles: { reps: "تكرار", seconds: "ثانية", minutes: "دقيقة", miles: "ميل", laps: "لفة", sets: "مجموعة" } }
  };
  var message = messages[language] || messages.en;
  var activityNames = {
    es: { "push ups": "flexiones", "push up": "flexión", "squats": "sentadillas", "squat": "sentadilla", "crunches": "abdominales", "wall sits": "sentadillas isométricas", "jumping jacks": "saltos de tijera", "lunges": "zancadas", "plank": "plancha", "burpees": "burpees", "high knees": "rodillas altas", "mountain climbers": "escaladores", "leg raises": "elevaciones de piernas", "glute bridges": "puentes de glúteos", "calf raises": "elevaciones de talones" },
    fr: { "push ups": "pompes", "push up": "pompe", "squats": "squats", "squat": "squat", "crunches": "abdominaux", "wall sits": "chaise contre le mur", "jumping jacks": "sauts en étoile", "lunges": "fentes", "plank": "gainage", "burpees": "burpees", "high knees": "montées de genoux", "mountain climbers": "grimpeurs", "leg raises": "relevés de jambes", "glute bridges": "ponts fessiers", "calf raises": "extensions des mollets" },
    ru: { "push ups": "отжимания", "push up": "отжимание", "squats": "приседания", "squat": "приседание", "crunches": "скручивания", "wall sits": "стульчик у стены", "jumping jacks": "прыжки с разведением рук и ног", "lunges": "выпады", "plank": "планка", "burpees": "берпи", "high knees": "бег с высоким подниманием колен", "mountain climbers": "альпинист", "leg raises": "подъёмы ног", "glute bridges": "ягодичный мостик", "calf raises": "подъёмы на носки" },
    ar: { "push ups": "تمارين الضغط", "push up": "تمرين ضغط", "squats": "القرفصاء", "squat": "قرفصاء", "crunches": "تمارين البطن", "wall sits": "الجلوس على الحائط", "jumping jacks": "القفز مع فتح الذراعين والساقين", "lunges": "الاندفاع", "plank": "البلانك", "burpees": "بيربي", "high knees": "رفع الركبتين", "mountain climbers": "متسلق الجبل", "leg raises": "رفع الساقين", "glute bridges": "جسر الأرداف", "calf raises": "رفع الكعبين" }
  };

  var section = document.getElementById("global-challenge");
  var nameEl = document.getElementById("global-name");
  var totalEl = document.getElementById("global-total");
  var countdownEl = document.getElementById("global-countdown");
  var timeEl = document.getElementById("global-time");
  var completeEl = document.getElementById("global-complete");
  if (!section || !nameEl || !totalEl || !countdownEl || !timeEl || !completeEl) return;

  /** Mirrors Challenge.getLabel(): the unit loses its "s" for a single one. */
  function label(unit, amount) {
    if (amount === 1 && unit.charAt(unit.length - 1) === "s") return unit.slice(0, -1);
    return unit;
  }

  /**
   * Mirrors Challenge.displayText so the banner reads exactly like the app:
   * "7 Push Ups", "Wall Sits for 35 seconds", "Walking 3 miles".
   */
  function displayText(challenge) {
    var amount = challenge.amount;
    var name = localizedActivity(challenge.activityName);
    var unit = localizedUnit(challenge.unit || "", amount);

    switch (challenge.unit) {
      case "reps":
        return amount + " " + name;
      case "seconds":
      case "minutes":
        if (language === "ru") return name + " — " + amount + " " + unit;
        return name + " " + message.for + " " + amount + " " + unit;
      case "miles":
      case "laps":
      case "sets":
        return name + " " + amount + " " + unit;
      default:
        return amount + " " + name;
    }
  }

  /** Mirrors Challenge.timeRemaining in the app so both read identically. */
  function timeRemaining(endTime) {
    var secondsLeft = Math.floor((endTime - Date.now()) / 1000);
    if (secondsLeft <= 0) return "0" + message.second;

    var hours = Math.floor(secondsLeft / 3600);
    var minutes = Math.floor((secondsLeft % 3600) / 60);
    var seconds = secondsLeft % 60;

    if (hours > 0) return hours + message.hour + " " + minutes + message.minute;
    if (minutes > 0) return minutes + message.minute + " " + seconds + message.second;
    return seconds + message.second;
  }

  /**
   * Press-and-hold sweeps the lime fill like the app's button does, and only
   * opens the App Store once the fill completes -- releasing early cancels it.
   *
   * The element stays an anchor for its semantics and keyboard behaviour, but a
   * pointer click has to be suppressed: otherwise the browser follows the href
   * the moment the press is released, long before the fill has run. A
   * keyboard-triggered click reports detail === 0, so that one is let through
   * and Enter/Space still activate the link normally.
   */
  function wireHold(anchor) {
    var timer = null;

    var stop = function () {
      window.clearTimeout(timer);
      timer = null;
      anchor.classList.remove("is-holding");
    };

    anchor.addEventListener("click", function (event) {
      if (event.detail > 0) event.preventDefault();
    });

    anchor.addEventListener("pointerdown", function () {
      if (timer) return;
      anchor.classList.add("is-holding");
      timer = window.setTimeout(function () {
        stop();
        window.location.href = anchor.href;
      }, HOLD_MS);
    });

    ["pointerup", "pointerleave", "pointercancel"].forEach(function (event) {
      anchor.addEventListener(event, stop);
    });
  }

  function render(challenge) {
    // Totals are cached for a few minutes, so a challenge can expire between
    // the Worker generating this and the page reading it.
    if (challenge.endTime <= Date.now()) return;

    nameEl.textContent = displayText(challenge);
    totalEl.textContent =
      challenge.totalAmount.toLocaleString(pageLocale) +
      (challenge.unit ? " " + localizedUnit(challenge.unit, challenge.totalAmount) : "") +
      " " + message.completed;

    section.hidden = false;

    var tick = function () {
      if (challenge.endTime <= Date.now()) {
        countdownEl.hidden = true;
        window.clearInterval(timer);
        return;
      }
      timeEl.textContent = timeRemaining(challenge.endTime);
    };
    tick();
    countdownEl.hidden = false;
    var timer = window.setInterval(tick, 1000);

    wireHold(completeEl);
  }

  // cache: "no-store" is deliberate. Before the Worker served this path it fell
  // through to GitHub Pages, which answered with a permanent redirect to www --
  // and browsers keep a 301 indefinitely, so any visitor who loaded the page in
  // that window would fetch www forever, miss CORS, and never see the banner.
  // Bypassing the browser cache sidesteps that poisoned entry. Cloudflare still
  // serves this from its edge (s-maxage), so it costs no extra CloudKit work.
  fetch(ENDPOINT, { mode: "cors", cache: "no-store" })
    .then(function (response) {
      if (!response.ok) throw new Error("stats " + response.status);
      return response.json();
    })
    .then(function (data) {
      if (data && data.challenge) render(data.challenge);
    })
    .catch(function () {
      /* Leave the banner hidden -- the page reads fine without it. */
    });
})();

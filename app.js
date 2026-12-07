// app.js — логика квеста «Элик знакомит с народами Удмуртии»
// Данные берём из data.json (содержание отделено от кода, п. 4.6).

// Состояние прогресса. Сохраняется в localStorage (п. 4.6).
const STORAGE_KEY = "ethnokod_state_v1";

// Начальное состояние. Каждый вызов создаёт НОВЫЕ объекты и массивы:
// иначе ответы «записываются» в эталон и сброс не очищает их.
function freshState() {
  return {
    openedCards: [],      // id открытых карточек
    answeredQuiz: {},     // { index: selectedOption }
    gameDone: false,      // пройдена ли мини-игра
    mapSeen: false        // просмотрена ли карта
  };
}

let state = freshState();
let data = null;

// Утилита: безопасный вывод текста (п. 4.6 — без innerHTML)
function setText(el, text) {
  el.textContent = String(text);
}

// Загрузка данных из JSON
async function loadData() {
  const res = await fetch("data.json");
  if (!res.ok) throw new Error("Не удалось загрузить data.json");
  return res.json();
}

// Загрузка состояния из localStorage
function loadState() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) state = { ...freshState(), ...JSON.parse(raw) };
  } catch (e) {
    state = freshState();
  }
}

// Сохранение состояния
function saveState() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch (e) {
    // localStorage может быть недоступен — не критично
  }
}

// Подсчёт прогресса по реальным действиям (п. 4.6)
function calcProgress() {
  if (!data) return { done: 0, total: 1, percent: 0 };

  const totalCards = data.peoples.length;
  const totalQuiz = data.quiz.length;
  const total = totalCards + totalQuiz + 1 /* игра */ + 1 /* карта */;

  const doneCards = state.openedCards.length;
  const doneQuiz = Object.keys(state.answeredQuiz).length;
  const doneGame = state.gameDone ? 1 : 0;
  const doneMap = state.mapSeen ? 1 : 0;

  const done = doneCards + doneQuiz + doneGame + doneMap;
  return { done, total, percent: Math.round((done / total) * 100) };
}

// Обновление индикатора прогресса
function renderProgress() {
  const { done, total, percent } = calcProgress();
  document.getElementById("progress-text").textContent = `${done} / ${total}`;
  document.getElementById("progress-fill").style.width = percent + "%";
  const bar = document.getElementById("progress-bar");
  bar.setAttribute("aria-valuenow", String(percent));

  // Экран завершения (п. 4.6)
  const finish = document.getElementById("finish");
  finish.hidden = done < total;
}

// Рендер карточек народов
function renderCards() {
  const wrap = document.getElementById("cards");
  wrap.textContent = ""; // очистка без innerHTML

  data.peoples.forEach((p) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "card" + (state.openedCards.includes(p.id) ? " opened" : "");
    btn.setAttribute("aria-pressed", state.openedCards.includes(p.id) ? "true" : "false");

    const h3 = document.createElement("h3");
    setText(h3, `${p.emoji} ${p.name}`);

    const pFact = document.createElement("p");
    // Открытую карточку показываем сразу, закрытую — как «нажми»
    setText(pFact, state.openedCards.includes(p.id) ? p.fact : "Нажми, чтобы открыть факт");

    btn.appendChild(h3);
    btn.appendChild(pFact);

    // Клик и клавиатура работают одинаково (кнопка — доступно)
    btn.addEventListener("click", () => {
      if (!state.openedCards.includes(p.id)) {
        state.openedCards.push(p.id);
        saveState();
        renderCards();
        renderProgress();
      }
    });

    wrap.appendChild(btn);
  });
}

// Рендер теста
function renderQuiz() {
  const wrap = document.getElementById("quiz");
  wrap.textContent = "";

  data.quiz.forEach((q, qi) => {
    const box = document.createElement("div");
    box.className = "question";

    const h3 = document.createElement("h3");
    setText(h3, `Вопрос ${qi + 1}. ${q.question}`);
    box.appendChild(h3);

    const opts = document.createElement("div");
    opts.className = "options";

    const selected = state.answeredQuiz[qi];

    q.options.forEach((opt, oi) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn";
      setText(btn, opt);

      if (selected !== undefined) {
        // Подсветка + текстовая метка: результат доступен не только цветом
        if (oi === q.answer) {
          btn.classList.add("ok");
          btn.setAttribute("aria-label", `${opt} — правильный ответ`);
        } else if (oi === selected) {
          btn.classList.add("err");
          btn.setAttribute("aria-label", `${opt} — неправильный ответ`);
        }
        btn.disabled = true;
      }

      btn.addEventListener("click", () => {
        state.answeredQuiz[qi] = oi;
        saveState();
        renderQuiz();
        renderProgress();
      });

      opts.appendChild(btn);
    });

    box.appendChild(opts);

    if (selected !== undefined) {
      const feedback = document.createElement("p");
      feedback.className = "feedback";
      feedback.setAttribute("role", "status");
      if (selected === q.answer) {
        feedback.classList.add("ok-text");
        setText(feedback, "✓ Верно!");
      } else {
        feedback.classList.add("err-text");
        setText(feedback, `✘ Неверно. Правильный ответ: ${q.options[q.answer]}`);
      }
      box.appendChild(feedback);
    }

    wrap.appendChild(box);
  });
}

// Рендер мини-игры «Собери факты»
function renderGame() {
  const wrap = document.getElementById("game");
  wrap.textContent = "";

  if (state.gameDone) {
    const p = document.createElement("p");
    p.className = "feedback ok-text";
    p.setAttribute("role", "status");
    setText(p, "✅ Мини-игра пройдена! Отличная работа.");
    wrap.appendChild(p);
    return;
  }

  // Вопрос мини-игры хранится в data.json (содержание отделено от кода)
  const g = data.game;
  const box = document.createElement("div");
  box.className = "question";

  const h3 = document.createElement("h3");
  setText(h3, g.question);
  box.appendChild(h3);

  const opts = document.createElement("div");
  opts.className = "options";

  const feedback = document.createElement("p");
  feedback.className = "feedback";
  feedback.setAttribute("role", "status");

  g.options.forEach((opt, oi) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn";
    setText(btn, opt);

    btn.addEventListener("click", () => {
      if (oi === g.answer) {
        state.gameDone = true;
        saveState();
        renderGame();
        renderProgress();
      } else {
        btn.classList.add("err");
        btn.disabled = true;
        btn.setAttribute("aria-label", `${opt} — неправильный ответ`);
        feedback.classList.add("err-text");
        setText(feedback, "✘ Неверно. Попробуй другой вариант.");
      }
    });

    opts.appendChild(btn);
  });

  box.appendChild(opts);
  box.appendChild(feedback);
  wrap.appendChild(box);
}

// Рендер карты народов
function renderMap() {
  const wrap = document.getElementById("map");
  wrap.textContent = "";

  data.peoples.forEach((p) => {
    const li = document.createElement("li");
    setText(li, `${p.emoji} ${p.name}`);
    wrap.appendChild(li);
  });
}

// Карта считается пройденной только когда пользователь её реально увидел
let mapObserver = null;

function markMapSeen() {
  if (state.mapSeen) return;
  state.mapSeen = true;
  saveState();
  renderProgress();
}

function armMapWatcher() {
  if (mapObserver) {
    mapObserver.disconnect();
    mapObserver = null;
  }
  if (state.mapSeen) return;

  const mapEl = document.getElementById("map");
  if ("IntersectionObserver" in window) {
    mapObserver = new IntersectionObserver((entries, observer) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        observer.disconnect();
        mapObserver = null;
        markMapSeen();
      }
    }, { threshold: 0.3 });
    mapObserver.observe(mapEl);
  } else {
    // Старые браузеры: считаем просмотром клик по карте
    mapEl.addEventListener("click", markMapSeen, { once: true });
  }
}

// Кнопка «Начать заново» (п. 4.6)
function bindReset() {
  document.getElementById("reset-btn").addEventListener("click", () => {
    state = freshState();
    saveState();
    renderAll();
  });
}

// Полный рендер
function renderAll() {
  renderCards();
  renderQuiz();
  renderGame();
  renderMap();
  renderProgress();
  armMapWatcher();
}

// Точка входа
async function init() {
  loadState();
  try {
    data = await loadData();
  } catch (e) {
    document.getElementById("greeting").textContent =
      "Ошибка загрузки данных. Откройте проект через локальный сервер (например, python -m http.server).";
    return;
  }

  // Приветствие от Элика
  document.getElementById("greeting").textContent = data.character.greeting;

  bindReset();
  renderAll();
}

init();

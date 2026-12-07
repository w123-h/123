// Общий словарь интерфейса: русский / английский.
"use strict";

const I18N = {
  ru: {
    app_title: "Командный Kanban",
    login_title: "Вход — Командный Kanban",
    board_title: "Доска — Командный Kanban",
    login_heading: "Командный Kanban",
    login_sub_login: "Войдите, чтобы работать с доской вместе с командой.",
    login_sub_register: "Создайте аккаунт, чтобы присоединиться к команде.",
    label_username: "Логин",
    label_display_name: "Имя в интерфейсе",
    label_password: "Пароль",
    label_confirm_password: "Повторите пароль",
    sign_in: "Войти",
    sign_up: "Зарегистрироваться",
    first_time: "Впервые здесь? Зарегистрируйтесь",
    have_account: "Уже есть аккаунт? Войти",
    language: "Язык",
    lang_ru: "Русский",
    lang_en: "English",
    error_bad_credentials: "Неверный логин или пароль",
    error_user_exists: "Этот логин уже занят",
    error_network: "Нет связи с сервером",
    error_fill_fields: "Заполните все поля",
    error_password_mismatch: "Пароли не совпадают",
    error_password_short: "Пароль должен быть не короче 6 символов",
    error_username_short: "Логин должен быть не короче 3 символов",
    online_connecting: "Онлайн: подключение...",
    online_disconnected: "Онлайн: нет связи",
    online_prefix: "Онлайн: ",
    logout: "Выйти",
    new_task_placeholder: "Название новой задачи...",
    add_task: "Добавить задачу",
    col_todo: "К выполнению",
    col_in_progress: "В работе",
    col_done: "Готово",
    task_by: "от ",
    move_to: "Переместить в ",
    task_completed: "Задача завершена",
    delete_task: "Удалить",
    column_empty: "Пока пусто",
    board_hint: "Изменения появляются у всех участников сразу. Можно перетащить карточку мышью или нажать стрелку.",
    realtime_label: "реальное время"
  },
  en: {
    app_title: "Team Kanban",
    login_title: "Sign in — Team Kanban",
    board_title: "Board — Team Kanban",
    login_heading: "Team Kanban",
    login_sub_login: "Sign in to work on the board with your team.",
    login_sub_register: "Create an account to join your team.",
    label_username: "Username",
    label_display_name: "Display name",
    label_password: "Password",
    label_confirm_password: "Confirm password",
    sign_in: "Sign in",
    sign_up: "Sign up",
    first_time: "First time here? Create an account",
    have_account: "Already have an account? Sign in",
    language: "Language",
    lang_ru: "Russian",
    lang_en: "English",
    error_bad_credentials: "Invalid username or password",
    error_user_exists: "This username is already taken",
    error_network: "Cannot connect to the server",
    error_fill_fields: "Please fill in all fields",
    error_password_mismatch: "Passwords do not match",
    error_password_short: "Password must be at least 6 characters",
    error_username_short: "Username must be at least 3 characters",
    online_connecting: "Online: connecting...",
    online_disconnected: "Online: disconnected",
    online_prefix: "Online: ",
    logout: "Sign out",
    new_task_placeholder: "New task title...",
    add_task: "Add task",
    col_todo: "To Do",
    col_in_progress: "In Progress",
    col_done: "Done",
    task_by: "by ",
    move_to: "Move to ",
    task_completed: "Task completed",
    delete_task: "Delete",
    column_empty: "Nothing here yet",
    board_hint: "Changes appear for everyone instantly. Drag a card or use the arrow button.",
    realtime_label: "real-time"
  }
};

const LANG_STORAGE_KEY = "kanban_lang";
let currentLang = localStorage.getItem(LANG_STORAGE_KEY) || "ru";
if (!I18N[currentLang]) currentLang = "ru";

function t(key) {
  return (I18N[currentLang] || I18N.ru)[key] || (I18N.ru[key] || key);
}

function getLang() {
  return currentLang;
}

function applyTranslations(root = document) {
  root.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.getAttribute("data-i18n"));
  });
  root.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
    node.placeholder = t(node.getAttribute("data-i18n-placeholder"));
  });
  root.querySelectorAll("[data-i18n-title]").forEach((node) => {
    node.title = t(node.getAttribute("data-i18n-title"));
  });
  root.querySelectorAll("[data-i18n-aria]").forEach((node) => {
    node.setAttribute("aria-label", t(node.getAttribute("data-i18n-aria")));
  });
  const titleKey = document.body.getAttribute("data-page-title");
  if (titleKey) document.title = t(titleKey);
  document.documentElement.lang = currentLang;
}

function setLang(lang, notify = true) {
  if (!I18N[lang]) return;
  currentLang = lang;
  localStorage.setItem(LANG_STORAGE_KEY, lang);
  applyTranslations();
  const select = document.getElementById("lang-select");
  if (select) select.value = lang;
  if (notify) {
    window.dispatchEvent(new CustomEvent("languagechange", { detail: { language: lang } }));
  }
}

applyTranslations();

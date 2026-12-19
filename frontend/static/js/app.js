/* Модуль 2: меню, слайдер, уведомления, проверка форм. Модуль 3: отправка заявки через API */
(function () {
  "use strict";

  /* ---------- уведомления ---------- */
  var toastBox = document.getElementById("toasts");
  function showToast(message, type) {
    var p = document.createElement("p");
    p.className = "toast " + (type || "info");
    p.textContent = message;
    toastBox.appendChild(p);
    dismiss(p);
  }
  function dismiss(el) {
    setTimeout(function () { el.classList.add("hide"); }, 4000);
    setTimeout(function () { el.remove(); }, 4500);
  }
  if (toastBox) { toastBox.querySelectorAll(".toast").forEach(dismiss); }

  /* ---------- бургер-меню ---------- */
  var burger = document.getElementById("burger"), menu = document.getElementById("menu");
  if (burger && menu) {
    burger.addEventListener("click", function () {
      var open = menu.classList.toggle("open");
      burger.setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && menu.classList.contains("open")) { burger.click(); burger.focus(); }
    });
  }

  /* ---------- слайдер: 4 слайда, автопрокрутка 3 с, кнопки вперёд/назад ---------- */
  var slider = document.querySelector(".slider");
  if (slider) {
    var track = slider.querySelector(".slides"), slides = slider.querySelectorAll(".slide");
    var index = 0, timer = null, playing = true;
    var pauseBtn = slider.querySelector(".pause");
    var show = function (i) {
      index = (i + slides.length) % slides.length;
      track.style.transform = "translateX(" + (-index * 100) + "%)";
      slides.forEach(function (s, n) { s.setAttribute("aria-hidden", String(n !== index)); });
    };
    var start = function () { stop(); timer = setInterval(function () { show(index + 1); }, 3000); };
    var stop = function () { if (timer) { clearInterval(timer); timer = null; } };
    slider.querySelector(".next").addEventListener("click", function () { show(index + 1); if (playing) start(); });
    slider.querySelector(".prev").addEventListener("click", function () { show(index - 1); if (playing) start(); });
    pauseBtn.addEventListener("click", function () {
      playing = !playing;
      pauseBtn.textContent = playing ? "Пауза" : "Играть";
      pauseBtn.setAttribute("aria-pressed", String(!playing));
      playing ? start() : stop();
    });
    slider.addEventListener("mouseenter", stop);
    slider.addEventListener("mouseleave", function () { if (playing) start(); });
    show(0); start();
  }

  /* ---------- проверка форм ---------- */
  var RULES = {
    login: [/^[A-Za-z0-9]{6,50}$/, "Логин: только латиница и цифры, не короче 6 символов."],
    password: [/^.{8,}$/, "Пароль не короче 8 символов."],
    full_name: [/^[A-Za-zА-Яа-яЁё-]+( [A-Za-zА-Яа-яЁё-]+)+$/, "ФИО: минимум два слова, только буквы."],
    phone: [/^8\(\d{3}\)\d{3}-\d{2}-\d{2}$/, "Телефон в формате 8(XXX)XXX-XX-XX."],
    email: [/^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/, "Введите корректный e-mail."]
  };
  var EMPTY = { login: "Введите логин.", password: "Введите пароль.", full_name: "Введите ФИО.",
    phone: "Введите телефон.", email: "Введите e-mail.", performance_id: "Выберите спектакль из списка.",
    tickets_qty: "Количество билетов: от 1 до 10." };

  function errBox(input) {
    var box = document.getElementById("err-" + input.name);
    if (!box) {
      box = document.createElement("p"); box.className = "error"; box.id = "err-" + input.name;
      box.setAttribute("role", "alert"); input.parentNode.appendChild(box);
    }
    return box;
  }
  function setError(input, message) {
    errBox(input).textContent = message;
    input.setAttribute("aria-invalid", message ? "true" : "false");
    input.classList.remove("valid");
    if (message) { input.setAttribute("aria-describedby", "err-" + input.name); }
  }
  function check(input, strict) {
    var name = input.name, value = input.value.trim();
    if (name === "password") { value = input.value; }
    if (name === "full_name") { value = value.replace(/\s+/g, " "); }
    var message = "";
    if (!input.required && !value) { setError(input, ""); return true; }  /* необязательное поле пусто */
    if (name === "tickets_qty") {
      var n = parseInt(value, 10);
      if (!(n >= 1 && n <= 10)) { message = EMPTY[name]; }
    } else if (!value) {
      message = (strict || input.dataset.touched) ? (EMPTY[name] || "Заполните поле.") : "";
    } else if (RULES[name] && input.form.dataset.validate !== "required" && !RULES[name][0].test(value)) {
      message = RULES[name][1];
    }
    setError(input, message);
    if (!message && value) { input.classList.add("valid"); }
    return !message && !!value;
  }

  /* маска телефона: 8(XXX)XXX-XX-XX */
  document.querySelectorAll('input[name="phone"]').forEach(function (input) {
    input.addEventListener("input", function () {
      var d = input.value.replace(/\D/g, "");
      if (d[0] === "7") { d = "8" + d.slice(1); }
      d = d.slice(0, 11);
      var out = d.slice(0, 1);
      if (d.length > 1) { out += "(" + d.slice(1, 4); }
      if (d.length >= 4) { out += ")" + d.slice(4, 7); }
      if (d.length >= 7) { out += "-" + d.slice(7, 9); }
      if (d.length >= 9) { out += "-" + d.slice(9, 11); }
      input.value = out;
    });
  });

  /* проверка уникальности логина (запрос к /api/check-login) */
  var loginInput = document.querySelector('form[data-validate] input[name="login"][data-check-url]');
  if (loginInput) {
    var hint = document.getElementById("login-status"), wait = null;
    loginInput.addEventListener("input", function () {
      clearTimeout(wait);
      if (hint) { hint.textContent = ""; hint.className = "hint"; }
      if (!RULES.login[0].test(loginInput.value.trim())) { return; }
      wait = setTimeout(function () {
        fetch(loginInput.dataset.checkUrl + "?login=" + encodeURIComponent(loginInput.value.trim()))
          .then(function (r) { return r.json(); })
          .then(function (data) {
            if (loginInput.value.trim() !== data.login) { return; }
            if (data.available) {
              setError(loginInput, ""); loginInput.classList.add("valid");
              if (hint) { hint.textContent = "Логин свободен."; hint.className = "hint ok"; }
            } else { setError(loginInput, data.message); }
          })
          .catch(function () { /* без сети проверит сервер */ });
      }, 350);
    });
  }

  document.querySelectorAll("form[data-validate]").forEach(function (form) {
    var fields = form.querySelectorAll("input[name]:not([type=hidden]), select[name]");
    fields.forEach(function (input) {
      input.addEventListener("blur", function () {
        input.dataset.touched = "1";
        if (form.dataset.pressing) { return; }  /* не сдвигаем кнопку, пока на неё нажимают */
        check(input, false);
      });
      input.addEventListener("input", function () { if (input.getAttribute("aria-invalid") === "true") { check(input, true); } });
    });
    var press = form.querySelector("button[type=submit]");
    if (press) {
      press.addEventListener("pointerdown", function () {
        form.dataset.pressing = "1";
        setTimeout(function () { delete form.dataset.pressing; }, 600);
      });
    }
    form.addEventListener("submit", function (e) {
      delete form.dataset.pressing;
      var first = null;
      fields.forEach(function (input) {
        if (input.type === "checkbox") { return; }
        var okay = input.tagName === "SELECT" && input.name === "payment" ? true : check(input, true);
        if (!okay && !first) { first = input; }
      });
      if (first) { e.preventDefault(); first.focus(); showToast("Проверьте выделенные поля.", "error"); }
    });
  });

  /* ---------- модуль 3: создание заявки через API без перезагрузки страницы ---------- */
  var apiForm = document.querySelector("form[data-api]");
  if (apiForm && window.fetch) {
    apiForm.addEventListener("submit", function (e) {
      if (e.defaultPrevented) { return; }  /* ошибки проверки уже показаны */
      e.preventDefault();
      var btn = apiForm.querySelector("button[type=submit]"), loader = btn.querySelector(".loader");
      var data = {};
      new FormData(apiForm).forEach(function (v, k) { if (k !== "csrf_token") { data[k] = v; } });
      btn.disabled = true; loader.hidden = false;
      var token = document.querySelector('meta[name="csrf-token"]').content;
      fetch(apiForm.dataset.api, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": token },
        body: JSON.stringify(data)
      })
        .then(function (r) { return r.json().then(function (body) { return { ok: r.ok, body: body }; }); })
        .then(function (res) {
          if (!res.ok) {
            var errors = res.body.errors || {}, first = null;
            Object.keys(errors).forEach(function (name) {
              var field = apiForm.elements[name];
              if (field) { setError(field, errors[name]); first = first || field; }
            });
            if (!first) { showToast(res.body.error || "Не удалось создать заявку.", "error"); }
            else { first.focus(); showToast("Проверьте выделенные поля.", "error"); }
            return null;
          }
          showToast("Заявка №" + res.body.id + " создана.", "success");
          apiForm.reset();
          apiForm.querySelectorAll(".valid").forEach(function (el) { el.classList.remove("valid"); });
          var query = location.search ? "&" + location.search.slice(1) : "";
          return fetch(apiForm.dataset.list + query).then(function (r) { return r.text(); }).then(function (html) {
            document.getElementById("req-list").innerHTML = html;
            var row = document.querySelector("#req-list tbody tr");
            if (row) { row.classList.add("new"); }
          });
        })
        .catch(function () { showToast("Нет связи с сервером. Попробуйте ещё раз.", "error"); })
        .then(function () { btn.disabled = false; loader.hidden = true; });
    });
  }
})();

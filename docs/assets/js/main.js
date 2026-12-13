(function () {
  "use strict";

  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = toggle.getAttribute("aria-expanded") === "true";
      toggle.setAttribute("aria-expanded", String(!open));
      nav.classList.toggle("is-open", !open);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("is-open")) {
        toggle.setAttribute("aria-expanded", "false");
        nav.classList.remove("is-open");
        toggle.focus();
      }
    });
  }

  var filterBox = document.querySelector(".filters");
  if (filterBox) {
    var buttons = Array.prototype.slice.call(filterBox.querySelectorAll(".filter"));
    var items = Array.prototype.slice.call(document.querySelectorAll(".work-grid > li"));
    var count = filterBox.querySelector(".filters__count");
    filterBox.hidden = false;

    var apply = function (cat, updateUrl) {
      var shown = 0;
      items.forEach(function (li) {
        var cats = (li.querySelector("[data-cats]").getAttribute("data-cats") || "").split(" ");
        var match = cat === "all" || cats.indexOf(cat) !== -1;
        li.hidden = !match;
        if (match) shown++;
      });
      var active = null;
      buttons.forEach(function (b) {
        var on = b.getAttribute("data-filter") === cat;
        b.setAttribute("aria-pressed", String(on));
        if (on) active = b;
      });
      if (!active) return apply("all", updateUrl);
      count.textContent = shown + (shown === 1 ? " project" : " projects") +
        (cat === "all" ? "" : " in " + active.textContent.toLowerCase());
      if (updateUrl && window.history && history.replaceState) {
        var url = cat === "all" ? location.pathname : location.pathname + "?category=" + cat;
        history.replaceState(null, "", url);
      }
    };

    buttons.forEach(function (b) {
      b.addEventListener("click", function () { apply(b.getAttribute("data-filter"), true); });
    });
    var params = new URLSearchParams(location.search);
    apply(params.get("category") || "all", false);
  }

  var dialog = document.querySelector(".lightbox");
  var links = Array.prototype.slice.call(document.querySelectorAll(".gallery__link"));
  if (dialog && links.length && typeof dialog.showModal === "function") {
    var img = dialog.querySelector("img");
    var cap = dialog.querySelector("figcaption");
    var prev = dialog.querySelector(".lightbox__prev");
    var next = dialog.querySelector(".lightbox__next");
    var close = dialog.querySelector(".lightbox__close");
    var index = 0;
    var opener = null;

    var show = function (i) {
      index = (i + links.length) % links.length;
      var link = links[index];
      var thumb = link.querySelector("img");
      img.src = link.getAttribute("href");
      img.alt = thumb ? thumb.alt : "";
      cap.textContent = link.getAttribute("data-caption") || "";
    };
    if (links.length < 2) { prev.hidden = true; next.hidden = true; }

    links.forEach(function (link, i) {
      link.addEventListener("click", function (e) {
        e.preventDefault();
        opener = link;
        show(i);
        dialog.showModal();
        close.focus();
      });
    });
    prev.addEventListener("click", function () { show(index - 1); });
    next.addEventListener("click", function () { show(index + 1); });
    close.addEventListener("click", function () { dialog.close(); });
    dialog.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") show(index - 1);
      if (e.key === "ArrowRight") show(index + 1);
    });
    dialog.addEventListener("click", function (e) { if (e.target === dialog) dialog.close(); });
    dialog.addEventListener("close", function () { if (opener) opener.focus(); });
  }
})();

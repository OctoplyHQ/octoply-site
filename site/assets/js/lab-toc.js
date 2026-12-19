/* Rainworth Living Lab briefing: highlight the section being read in the
   contents column. The current section is the last one whose top has passed
   a line just under the sticky header; at the foot of the page it is the last. */
(function () {
  var links = Array.prototype.slice.call(document.querySelectorAll('.toc-sections a[href^="#"]'));
  if (!links.length) return;
  var items = links.map(function (a) {
    return { link: a, sec: document.getElementById(a.getAttribute("href").slice(1)) };
  }).filter(function (i) { return i.sec; });
  var current = null, queued = false;

  function pick() {
    queued = false;
    var header = document.querySelector(".site-header");
    var line = (header ? header.getBoundingClientRect().bottom : 0) + window.innerHeight * 0.25;
    var active = null;
    var atEnd = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
    if (atEnd) active = items[items.length - 1];
    else items.forEach(function (i) { if (i.sec.getBoundingClientRect().top <= line) active = i; });
    if (active === current) return;
    if (current) { current.link.classList.remove("is-active"); current.link.removeAttribute("aria-current"); }
    if (active) { active.link.classList.add("is-active"); active.link.setAttribute("aria-current", "location"); }
    current = active;
  }
  function queue() { if (!queued) { queued = true; window.requestAnimationFrame(pick); } }
  window.addEventListener("scroll", queue, { passive: true });
  window.addEventListener("resize", queue);
  window.addEventListener("hashchange", queue);
  pick();
})();

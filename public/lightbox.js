// Hide content images that fail to load (dead external hosts etc.).
document.addEventListener('error', function (e) {
  var el = e.target;
  if (el.tagName === 'IMG' && el.closest && el.closest('.content')) {
    el.style.display = 'none';
  }
}, true);

// Minimal dependency-free lightbox for gallery links (a[data-lb]).
// Three slides (prev / current / next) on a track; touch drags the track,
// release snaps to whichever picture has the most space (or flicks on).
(function () {
  var items = [], idx = 0;

  var box = document.createElement('div');
  box.id = 'lightbox';
  box.innerHTML =
    '<button class="lb-close" aria-label="Schließen">×</button>' +
    '<button class="lb-prev" aria-label="Zurück">‹</button>' +
    '<div class="lb-track">' +
      '<div class="lb-slide lb-s-prev"><span class="wm"><img alt=""></span></div>' +
      '<div class="lb-slide lb-s-cur"><span class="wm"><img alt=""></span></div>' +
      '<div class="lb-slide lb-s-next"><span class="wm"><img alt=""></span></div>' +
    '</div>' +
    '<button class="lb-next" aria-label="Weiter">›</button>' +
    '<div class="lb-caption"></div>';
  document.body.appendChild(box);
  var track = box.querySelector('.lb-track');
  var slides = {
    prev: box.querySelector('.lb-s-prev img'),
    cur: box.querySelector('.lb-s-cur img'),
    next: box.querySelector('.lb-s-next img')
  };
  var cap = box.querySelector('.lb-caption');
  var slideEls = {
    prev: box.querySelector('.lb-s-prev'),
    next: box.querySelector('.lb-s-next')
  };

  // Position the neighbour slides by real image widths (fixed gutter between
  // picture edges) — with slides a full viewport apart, narrow images on big
  // screens would stay invisible until the very end of the snap.
  var GUTTER = 40, offL = 0, offR = 0;
  function layout() {
    var w = track.clientWidth || innerWidth;
    var cw = slides.cur.getBoundingClientRect().width || w;
    var pw = slides.prev.getBoundingClientRect().width || w;
    var nw = slides.next.getBoundingClientRect().width || w;
    // adjacent with a gutter — but never closer than "just off-screen at rest"
    offL = Math.max((cw + pw) / 2 + GUTTER, w / 2 + pw / 2 + 1);
    offR = Math.max((cw + nw) / 2 + GUTTER, w / 2 + nw / 2 + 1);
    slideEls.prev.style.transform = 'translateX(' + (-offL) + 'px)';
    slideEls.next.style.transform = 'translateX(' + offR + 'px)';
  }
  [slides.prev, slides.cur, slides.next].forEach(function (im) {
    im.addEventListener('load', layout);
  });
  window.addEventListener('resize', function () {
    if (box.classList.contains('open')) layout();
  });

  // Solo pictures without a link to a bigger version: make them zoomable too
  // (lightbox shows the same file). Emoticons/icons are skipped.
  var pageGroup = document.querySelector('.content a[data-lb^="p"]');
  pageGroup = pageGroup ? pageGroup.getAttribute('data-lb') : 'page';
  Array.prototype.forEach.call(document.querySelectorAll('.content img'), function (im) {
    if (im.closest('a, .gallery-grid, .card')) return;
    var src = im.getAttribute('src') || '';
    if (/smil|emot|icon_|\/images\/\w*\.gif$/i.test(src)) return;
    var w = parseInt(im.getAttribute('width'), 10) || im.naturalWidth || 0;
    if (w && w < 120) return;
    var a = document.createElement('a');
    a.href = src;
    a.setAttribute('data-lb', pageGroup);
    var fc = im.closest('figure') && im.closest('figure').querySelector('figcaption');
    var c = (fc && fc.textContent.trim()) || im.getAttribute('alt') || im.getAttribute('title') || '';
    if (/\.(jpe?g|png|gif|webp)$/i.test(c)) c = '';
    a.setAttribute('data-caption', c);
    im.parentNode.insertBefore(a, im);
    a.appendChild(im);
  });

  // Safety net: any plain link to an image file inside article content
  // becomes a lightbox item too (gallery style), grouped per page.
  Array.prototype.forEach.call(
    document.querySelectorAll('.content a[href]:not([data-lb])'),
    function (a) {
      if (!/\.(jpe?g|png|gif|webp)(\?.*)?$/i.test(a.getAttribute('href'))) return;
      a.setAttribute('data-lb', 'page');
      if (!a.hasAttribute('data-caption')) {
        var im = a.querySelector('img');
        var fc = a.closest('figure') && a.closest('figure').querySelector('figcaption');
        var c = (fc && fc.textContent.trim()) ||
          (im && (im.getAttribute('alt') || im.getAttribute('title'))) ||
          (im ? '' : a.textContent.trim());
        if (/\.(jpe?g|png|gif|webp)$/i.test(c)) c = '';   // bare filenames are no captions
        a.setAttribute('data-caption', c);
      }
    });

  function collect(group) {
    items = Array.prototype.slice.call(
      document.querySelectorAll('a[data-lb="' + group + '"]'));
  }
  function at(i) { return items[(i + items.length * 1000) % items.length]; }
  function setSlide(im, a) { im.src = a ? a.getAttribute('href') : ''; }

  // Put picture i in the middle, its neighbours left/right, track at rest.
  function show(i) {
    idx = (i + items.length) % items.length;
    var a = items[idx];
    track.classList.remove('anim');
    track.style.transform = '';
    setSlide(slides.cur, a);
    setSlide(slides.prev, items.length > 1 ? at(idx - 1) : null);
    setSlide(slides.next, items.length > 1 ? at(idx + 1) : null);
    cap.textContent = (a.getAttribute('data-caption') || '') +
      '  (' + (idx + 1) + '/' + items.length + ')';
    box.classList.add('open');
    layout();
  }
  function close() {
    box.classList.remove('open');
    box.style.opacity = '';
    track.classList.remove('anim');
    track.style.transform = '';
    slides.prev.src = slides.cur.src = slides.next.src = '';
    wAcc = wAccY = 0; wSwallow = false;
  }

  // Animate the track to a neighbour (dir = ±1) or back to rest (dir = 0).
  var sliding = false;
  function slideTo(dir, fromX) {
    if (sliding) return;
    sliding = true;
    track.classList.add('anim');
    track.style.transform = 'translateX(' + (dir > 0 ? -offR : dir < 0 ? offL : 0) + 'px)';
    var done = false;
    function finish() {
      if (done) return; done = true;
      track.removeEventListener('transitionend', finish);
      sliding = false;
      if (dir) show(idx + dir);           // re-centre on the new picture
      else { track.classList.remove('anim'); track.style.transform = ''; }
    }
    track.addEventListener('transitionend', finish);
    setTimeout(finish, 350);              // safety net if transitionend never fires
  }
  function step(dir) {
    if (items.length < 2) return;
    slideTo(dir);
  }

  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[data-lb]');
    if (a) {
      e.preventDefault();
      collect(a.getAttribute('data-lb'));
      show(items.indexOf(a));
    }
  });
  box.querySelector('.lb-close').addEventListener('click', close);
  box.querySelector('.lb-prev').addEventListener('click', function () { step(-1); });
  box.querySelector('.lb-next').addEventListener('click', function () { step(1); });
  box.addEventListener('click', function (e) {
    if (e.target === box || e.target.classList.contains('lb-slide')) close();
  });

  // Touch: drag the track with the finger; on release snap to the picture
  // with the most space (past half width), or flick on; quick swipe down = close.
  var t0 = null, axis = null, dx = 0, dy = 0;
  box.addEventListener('touchstart', function (e) {
    if (e.touches.length !== 1 || sliding) { t0 = null; return; }
    t0 = { x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now() };
    axis = null; dx = dy = 0;
    track.classList.remove('anim');
  }, { passive: true });
  box.addEventListener('touchmove', function (e) {
    if (!t0 || e.touches.length !== 1) return;
    dx = e.touches[0].clientX - t0.x;
    dy = e.touches[0].clientY - t0.y;
    if (!axis && (Math.abs(dx) > 8 || Math.abs(dy) > 8)) {
      axis = Math.abs(dx) > Math.abs(dy) ? 'x' : 'y';
    }
    if (axis === 'x' && items.length > 1) {
      track.style.transform = 'translateX(' + Math.max(-offR, Math.min(offL, dx)) + 'px)';
    }
  }, { passive: true });
  box.addEventListener('touchend', function (e) {
    if (!t0 || e.touches.length) return;
    var dt = Date.now() - t0.t;
    t0 = null;
    if (axis === 'x' && items.length > 1) {
      var w = track.clientWidth;
      var flick = dt < 300 && Math.abs(dx) > 30;       // fast short swipe counts too
      if (Math.abs(dx) > w / 2 || flick) slideTo(dx < 0 ? 1 : -1);
      else slideTo(0);
    } else if (axis === 'y' && Math.abs(dy) > 80 && dt < 600) {
      close();
    }
  }, { passive: true });
  box.addEventListener('touchcancel', function () { t0 = null; slideTo(0); }, { passive: true });

  // Trackpad: two-finger horizontal swipe (Mac / Windows precision touchpads,
  // also horizontal mouse wheels) drags the track just like a touch swipe.
  // There is no "gesture end" event, so we snap after a short quiet period —
  // or immediately once past the threshold — and then swallow the momentum tail.
  var wAcc = 0, wAccY = 0, wTimer = null, wLast = 0, wSwallow = false, wMag = 0;
  box.addEventListener('wheel', function (e) {
    if (!box.classList.contains('open')) return;
    e.preventDefault();                              // page behind must not scroll
    var vertical = Math.abs(e.deltaY) > Math.abs(e.deltaX);
    if (!vertical && items.length < 2) return;
    var now = Date.now();
    var gap = now - wLast;
    var mag = Math.abs(vertical ? e.deltaY : e.deltaX);
    wLast = now;
    // Two-finger swipe up: pull the picture up and out (with fade) to dismiss.
    if (vertical) {
      if (sliding) { wSwallow = true; wMag = mag; return; }
      if (wSwallow) {
        var vFresh = gap >= 250 || (mag > 12 && mag > wMag * 1.2);
        wMag = mag;
        if (!vFresh) return;
        wSwallow = false;
      }
      wAccY = Math.max(0, wAccY + e.deltaY);
      track.classList.remove('anim');
      track.style.transform = 'translateY(' + (-wAccY) + 'px)';
      box.style.opacity = Math.max(0, 1 - wAccY / 500);
      clearTimeout(wTimer);
      if (wAccY > 160) { wSwallow = true; close(); return; }
      wTimer = setTimeout(function () {               // not enough: settle back
        wAccY = 0; wSwallow = true;
        track.classList.add('anim');
        track.style.transform = 'translateY(0px)';
        box.style.opacity = '';
        setTimeout(function () { track.classList.remove('anim'); track.style.transform = ''; }, 320);
      }, 140);
      return;
    }
    // After a snap, the trackpad keeps sending decaying momentum events for up
    // to a second or more. Those belong to the finished gesture: swallow them —
    // but momentum only ever decays, so a pause OR a delta jumping back up
    // means the user started a genuinely new swipe.
    if (sliding) { wSwallow = true; wMag = mag; return; }
    if (wSwallow) {
      var fresh = gap >= 250 || (mag > 12 && mag > wMag * 1.2);
      wMag = mag;
      if (!fresh) return;
      wSwallow = false;
    }
    var w = track.clientWidth;
    var threshold = Math.min(w / 2, 280);
    wAcc += e.deltaX;
    var acc = Math.max(-offL, Math.min(offR, wAcc));
    track.classList.remove('anim');
    track.style.transform = 'translateX(' + (-acc) + 'px)';
    clearTimeout(wTimer);
    if (Math.abs(acc) > threshold) {                 // enough space won: go
      wAcc = 0; wSwallow = true;
      slideTo(acc > 0 ? 1 : -1);
      return;
    }
    wTimer = setTimeout(function () {                // fingers lifted: snap
      var a = wAcc; wAcc = 0; wSwallow = true;
      slideTo(Math.abs(a) > threshold ? (a > 0 ? 1 : -1) : 0);
    }, 140);
  }, { passive: false });

  document.addEventListener('keydown', function (e) {
    if (!box.classList.contains('open')) return;
    if (e.key === 'Escape') close();
    if (e.key === 'ArrowLeft') step(-1);
    if (e.key === 'ArrowRight') step(1);
  });
})();

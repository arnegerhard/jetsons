// Swap the local preview for the real player on click. Without JavaScript the
// link simply opens the video on the provider's site.
document.addEventListener('click', function (e) {
  var a = e.target.closest && e.target.closest('.vclick > a');
  if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
  e.preventDefault();
  var box = a.parentNode;
  var src = box.getAttribute('data-embed');
  var f = document.createElement('iframe');
  f.src = src + (src.indexOf('?') < 0 ? '?' : '&') + 'autoplay=1';
  f.title = box.getAttribute('data-title') || 'Video';
  f.allow = 'autoplay; fullscreen; picture-in-picture; encrypted-media';
  f.setAttribute('allowfullscreen', '');
  f.referrerPolicy = 'strict-origin-when-cross-origin';
  box.replaceChild(f, a);
});

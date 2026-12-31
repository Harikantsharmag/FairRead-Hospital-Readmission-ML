// Runs before the page is drawn. Decides between the moving model and the still pictures.
(function () {
  var root = document.documentElement, q = location.search, can = false;
  try {
    var gl = document.createElement('canvas').getContext('webgl2'), info = gl && gl.getExtension('WEBGL_debug_renderer_info');
    var name = info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : '';
    can = !!gl && !/swiftshader|llvmpipe|basic render/i.test(name); // no graphics card: the pictures are the better page
    if (gl) { var lose = gl.getExtension('WEBGL_lose_context'); if (lose) lose.loseContext(); }
  } catch (e) { can = false; }
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) can = false;
  if (/[?&]view=still/.test(q)) can = false;
  if (/[?&]view=3d/.test(q)) can = true;
  if (can) root.className = 'live loading';
})();

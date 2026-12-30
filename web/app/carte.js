/* La carte des points chauds : où va chaque case, et ce qu'elle montre. Un seul fichier pour l'application (web/app/app.js, dans Popularité et pour les
   articles) et pour le simulateur du site (web/index.html) : les cartes se lisent de la même façon des deux côtés.
     cut, rows     deux façons de couper un rectangle en cases, la surface de chacune étant sa part ; place écrit le résultat sur les valeurs
     cell          une ligne reçue du serveur, prête à trouver sa place sur la carte de Popularité
     lay           la carte de Popularité entière : la place de chaque catégorie et de chaque case, et la hauteur qu'il faut pour tout lire
     inside        ce que montre une case de Popularité, en HTML
     box           la place d'une case, en style */
window.CARTE = (function () {
  'use strict';
  /* Une carte qui se lit. Le rectangle est coupé en deux, encore et encore, jusqu'à ce que chaque valeur ait le sien : sa surface est sa part,
     et les valeurs restent dans l'ordre, la plus grande en haut à gauche. Toutes les découpes sont essayées ; celle dont les cases se lisent le
     mieux gagne (la somme des réponses de leaf) et, à égalité, celle qui a les meilleures formes. C'est possible parce qu'il y a peu de valeurs
     (six catégories de trois cases : quelques milliers d'essais) ; la méthode habituelle va plus vite mais laisse des bandes trop fines pour un nom.
     list : [{ v }], la plus grande d'abord. leaf(item, w, h) dit comment se lit un rectangle de cette taille : { fit : de 0 à 1, bad : l'écart à une bonne forme }.
     Jusqu'à trois valeurs, on essaie toutes les coupes ; au-delà, les deux plus proches du milieu. Les essayer toutes bloquerait un téléphone.
     Rend { fit, bad, set } ; place() écrit ensuite x, y, w, h sur chaque valeur, et la réponse de leaf dans read. */
  function cut(list, w, h, leaf) {
    var sums = [0], k;
    for (k = 0; k < list.length; k++) sums.push(sums[k] + list[k].v);
    function go(lo, hi, x, y, w, h) {
      var best = null, i, dir, s, a, b, fit, bad;
      if (hi - lo === 1) { a = leaf(list[lo], w, h); return { fit: a.fit, bad: a.bad, set: [[lo, x, y, w, h, a]] }; }
      var from = lo + 1, to = hi;
      if (hi - lo > 3) {
        while (from < hi - 2 && sums[from] - sums[lo] < sums[hi] - sums[from]) from++;
        from = Math.max(lo + 1, from - 1); to = Math.min(hi, from + 2);
      }
      for (i = from; i < to; i++) {
        s = (sums[i] - sums[lo]) / (sums[hi] - sums[lo]);
        for (dir = 0; dir < 2; dir++) {   /* côte à côte, puis l'une au-dessus de l'autre */
          a = dir ? go(lo, i, x, y, w, h * s) : go(lo, i, x, y, w * s, h);
          b = dir ? go(i, hi, x, y + h * s, w, h * (1 - s)) : go(i, hi, x + w * s, y, w * (1 - s), h);
          fit = a.fit + b.fit; bad = a.bad + b.bad;
          if (!best || fit > best.fit + 1e-9 || (fit > best.fit - 1e-9 && bad < best.bad)) best = { fit: fit, bad: bad, set: a.set.concat(b.set) };
        }
      }
      return best;
    }
    return go(0, list.length, 0, 0, w, h);
  }
  /* Par rangées : de une à quatre valeurs côte à côte, toutes de la même hauteur, chacune large de sa part. L'ordre reste le même, et toutes les
     façons de couper la liste en rangées sont comparées. Même réponse que cut. */
  function rows(list, w, h, leaf) {
    var sums = [0], best = [{ fit: 0, bad: 0, set: [] }], most = Math.max(4, Math.round(w / 150)), i, j, k, a, x, y, cw, ch, fit, bad, set;
    list.forEach(function (o, n) { sums.push(sums[n] + o.v); });
    for (j = 1; j <= list.length; j++) for (i = Math.max(0, j - most); i < j; i++) {
      x = 0; y = h * sums[i] / sums[list.length]; ch = h * (sums[j] - sums[i]) / sums[list.length]; fit = best[i].fit; bad = best[i].bad; set = [];
      for (k = i; k < j; k++) { cw = w * list[k].v / (sums[j] - sums[i]); a = leaf(list[k], cw, ch); set.push([k, x, y, cw, ch, a]); x += cw; fit += a.fit; bad += a.bad; }
      if (!best[j] || fit > best[j].fit + 1e-9 || (fit > best[j].fit - 1e-9 && bad < best[j].bad)) best[j] = { fit: fit, bad: bad, set: best[i].set.concat(set) };
    }
    return best[list.length];
  }
  function place(list, res) { res.set.forEach(function (o) { var it = list[o[0]]; it.x = o[1]; it.y = o[2]; it.w = o[3]; it.h = o[4]; it.read = o[5]; }); }
  function box(o, w, h) { return 'left:' + (o.x / w * 100).toFixed(2) + '%;top:' + (o.y / h * 100).toFixed(2) + '%;width:' + (o.w / w * 100).toFixed(2) + '%;height:' + (o.h / h * 100).toFixed(2) + '%'; }
  function shape(w, h) { return Math.abs(Math.log(w / h / 1.1)); }          /* l'écart à la meilleure forme, un peu plus large que haute */

  /* ---- La carte de Popularité */
  var LEAST = 7600,          /* la plus petite case, en pixels carrés : de quoi écrire un nom et un nombre, et montrer un portrait */
    ROUNDS = [92, 76, 62, 52, 44, 38, 32, 28, 24], pen = null, SEEN = {};
  function zoom() { return parseFloat(getComputedStyle(document.documentElement).fontSize) / 16 || 1; }          /* 1, ou plus si la personne a demandé des lettres plus grandes */
  function em(text, weight) {          /* la largeur d'un texte, en parts de la taille des lettres */
    if (!pen) { pen = document.createElement('canvas').getContext('2d'); pen.face = getComputedStyle(document.documentElement).getPropertyValue('--sans') || 'sans-serif'; }
    pen.font = weight + ' 100px ' + pen.face;
    return pen.measureText(text).width / 100 + 0.02;
  }
  function words(name) { return name.split(/\s+/).map(function (w) { return [w, em(w, 700)]; }); }
  function short(title) { return title.replace(/\s*\([^()]*\)$/, '') || title; }          /* « Charles Leclerc (pilote automobile) » : la précision reste sur la page, et dans le nom lu à voix haute */
  function wrap(list, max, most, stop) {          /* les lignes d'un nom, most au plus, ou null s'il n'entre pas. stop : il peut s'arrêter en route, après un mot entier */
    var out = [], text = '', len = 0, i, w;
    for (i = 0; i < list.length; i++) {
      w = list[i][1];
      if (text && len + 0.26 + w <= max) { text += ' ' + list[i][0]; len += 0.26 + w; continue; }
      if (w > max || text && out.length === most - 1) {          /* un mot trop long, ou une ligne de trop */
        if (!stop || !text) return null;
        while (len + 0.9 > max && text.indexOf(' ') > 0) { text = text.replace(/ \S+$/, ''); len = em(text, 700); }
        if (len + 0.9 > max) return null;
        out.push([text + '…', len + 0.9]); out.cut = true;
        return out;
      }
      if (text) out.push([text, len]);
      text = list[i][0]; len = w;
    }
    out.push([text, len]);
    return out;
  }
  /* r : { id, title, brief, person, n, word, neutral, count, image, logo }. n : les notes de la période ; word : le mot de l'avis général, vide quand le résultat
     est masqué ; count : le nombre, écrit ; brief : le même nom, prénom en initiales. */
  function cell(r) {
    r.told = !!r.word;
    r.wc = em(r.count, 600) + (r.told ? 0 : 1.35); r.ww = r.told ? em(r.word, 700) : 0;
    r.names = [words(short(r.title))].concat(r.brief ? [words(r.brief)] : []);
    r.key = [r.id, r.word, r.count, r.names[0].reduce(function (acc, w) { return acc + w[1]; }, r.wc).toFixed(2)].join();          /* la largeur du nom en fait partie : la police de la page peut arriver après la première carte */
    return r;
  }
  /* Une case de w sur h pixels. Dans l'ordre : le nom, entier, qui ne passe à la ligne qu'entre deux mots ; le mot de l'avis ; le nombre de notes ; et le
     portrait, toujours en bas à droite, aussi grand que la place le permet. Chaque ligne est mesurée : le portrait ne touche aucun texte. Quand tout
     n'entre pas, on essaie dans cet ordre des lettres plus petites, un prénom en initiales (« J.-L. Mélenchon »), un portrait plus petit, puis sans le mot,
     sans le nombre. Un nom de personne n'est jamais coupé : s'il n'entre pas, la case garde le portrait, et son nom se lit à voix haute. Un titre long
     s'arrête après un mot entier, avec « … ».
     Rend { fit : ce qu'on en lit, de 0 à 1 ; names, size, told, count, pic }. Des milliers de tailles sont essayées pour une carte : SEEN s'en souvient. */
  function read(o, w, h) {
    var z = zoom.now, key = o.key + '|' + (w >> 1) + '|' + (h >> 1) + '|' + z, best = SEEN[key], small = 11 * z, line = 13.5 * z, iw = (w >> 1) * 2 - 12, ih = (h >> 1) * 2 - 9;
    if (best) return best;
    best = { fit: 0, names: [], size: 0, told: false, count: false, pic: 0 };
    function lay(names, size, told, count, cost) {
      var y = names.length * size * 1.14 + (names.length ? 2 : 0) + (told ? line : 0) + (count ? line : 0), pic = 0, i, d, top, at, ok, fit;
      if (y > ih + 1 || told && o.ww * small > iw || count && o.wc * small > iw) return;
      for (i = 0; i < ROUNDS.length && !pic; i++) {
        d = ROUNDS[i]; top = ih - d; ok = d <= iw && top >= 0; at = 0;
        names.forEach(function (n) { at += size * 1.14; if (at > top + 1 && n[1] * size + 4 > iw - d) ok = false; });
        if (names.length) at += 2;
        if (told) { at += line; if (at > top + 1 && o.ww * small + 4 > iw - d) ok = false; }
        if (count) { at += line; if (at > top + 1 && o.wc * small + 4 > iw - d) ok = false; }
        if (ok) pic = d;
      }
      fit = 1 - cost - (pic >= 32 ? 0 : pic >= 28 ? 0.03 : pic ? 0.06 : 0.3) - (told || !o.told ? 0 : o.neutral ? 0.2 : 0.12) - (count ? 0 : 0.3);
      if (fit > best.fit + 1e-9 || fit > best.fit - 1e-9 && size === best.size && pic > best.pic) best = { fit: fit, names: names.map(function (n) { return n[0]; }), size: size, told: told, count: count, pic: pic };
    }
    o.names.forEach(function (list, brief) {
      [13.5, 12.2, 11, 10].forEach(function (px) {
        (o.person ? [3] : [3, 2]).forEach(function (most) {          /* un titre long peut laisser sa troisième ligne à l'image */
          var size = px * z, lines = best.fit < 0.999 && wrap(list, iw / size, most, !o.person), cost = brief * 0.05 + (px < 11 ? 0.04 : 0);
          if (!lines) return;
          if (lines.cut) cost += 0.06 + 0.12 / lines.length;
          [[true, true], [false, true], [true, false], [false, false]].forEach(function (k) { if ((o.told || !k[0]) && best.fit < 0.999) lay(lines, size, k[0], k[1], cost); });
        });
      });
    });
    if (best.fit < 0.45) { [true, false].forEach(function (k) { lay([], 0, false, k, 0.6); }); }
    SEEN[key] = best;
    return best;
  }
  function whole(o, see) { return see.names.length && see.count && see.pic >= 28 && (see.told || !o.told); }          /* tout y est : le nom, le nombre, l'avis s'il est donné, un portrait où l'on reconnaît quelqu'un */
  /* La part de chaque case : celle de ses notes, et jamais moins que LEAST. Ce que les plus petites prennent en plus vient des autres, à proportion.
     Le nombre de notes est écrit dans chaque case : c'est lui qui fait foi. */
  function share(list, w, h, more) {
    var z = zoom.now, row = Math.min(46 * z * w, 90 * z * h) / Math.max(1, list.length - 1),          /* deux cases seules : la petite a de quoi faire une ligne, ou une colonne */
      left = w * h, least = Math.min(Math.max(LEAST * more * z * z, row), left * 0.8 / list.length), sum, low;
    do {
      sum = list.reduce(function (acc, o) { return acc + o.n; }, 0);
      low = list.filter(function (o) { return o.n / sum * left < least; });
      low.forEach(function (o) { o.v = least; });
      list = list.filter(function (o) { return low.indexOf(o) < 0; }); left -= least * low.length;
    } while (low.length && list.length);
    list.forEach(function (o) { o.v = o.n / sum * left; });
  }
  /* La carte entière. groups : [{ n, rows : des cases (cell), les plus notées d'abord }], dans l'ordre où les montrer. W : sa largeur ; room : la hauteur
     libre à l'écran ; head : la hauteur du titre d'une catégorie ; one : une seule catégorie, sans titre. Écrit la place de chaque catégorie et de chaque
     case, et ce que montre chaque case (see). Rend la hauteur : si une case ne montre pas tout, la carte s'allonge, jusqu'à ce qu'elles y arrivent toutes. */
  function lay(groups, W, room, head, one) {
    var all = [].concat.apply([], groups.map(function (g) { return g.rows; })), n = all.length, best = null, more, low, base;
    zoom.now = zoom();
    low = Math.min(W * 2.6, 11500 * n * Math.pow(zoom.now, 1.6) / W);
    base = Math.max(150, Math.min(Math.max(room, low), Math.max(W * 1.16, low)) * Math.max(0.4, Math.min(1, (n + groups.length) / 12)));
    function inner(g, w, h) {
      var iw = Math.max(w - 4, 1), ih = Math.max(h - 3 - head, 1), res;
      share(g.rows, iw, ih, more);
      res = (one ? rows : cut)(g.rows, iw, ih, function (o, cw, ch) { return { fit: read(o, cw, ch).fit, bad: shape(cw, ch) }; });
      res.iw = iw; res.ih = ih;
      return res;
    }
    [1, 1.12, 1.25, 1.4, 1.6, 1.85, 2.2].forEach(function (k) {
      var H = Math.round(base * k), left = 0, res;
      if (best && !best.left) return;
      more = k;
      share(all, W, H, more);
      groups.forEach(function (g) {          /* une catégorie : ses cases, la bande de son titre, et de quoi faire une colonne ou une rangée où l'on peut lire */
        g.v = g.rows.reduce(function (acc, o) { return acc + o.v; }, 0);
        g.v = Math.max(g.v + head * Math.min(W, Math.sqrt(g.v * 1.2)), groups.length > 1 ? Math.min((46 * zoom.now + head) * W, 92 * zoom.now * H) / (groups.length - 1) : 0);
      });
      res = rows(groups, W, H, inner);
      res.set.forEach(function (g) { g[5].set.forEach(function (c) { var o = groups[g[0]].rows[c[0]]; if (!whole(o, read(o, c[3], c[4]))) left++; }); });
      if (!best || left < best.left) best = { left: left, res: res, H: H };
    });
    place(groups, best.res);
    groups.forEach(function (g) { place(g.rows, g.read); g.rows.forEach(function (o) { o.see = read(o, o.w, o.h); }); });
    return best.H;
  }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  /* Le portrait ; ses initiales attendent dessous, et restent si la photo ne vient pas. photo : ce que la page ajoute à la balise de l'image. */
  function face(o, d, photo) {
    var list = short(o.title).split(/\s+/), marks = Array.from(list[0])[0] + (o.person && list.length > 1 ? Array.from(list[list.length - 1])[0] : '');
    return '<span class="hm-f" style="width:' + d + 'px;height:' + d + 'px;font-size:' + Math.round(d * 0.36) + 'px"><i>' + esc(marks.toUpperCase()) + '</i>' +
      (o.image ? '<img' + (o.logo ? ' class="logo"' : '') + ' src="' + esc(o.image) + '" alt="" referrerpolicy="no-referrer"' + (photo || '') + '>' : '') + '</span>';
  }
  function inside(o, lock, photo) {
    var see = o.see;
    return (see.names.length ? '<b style="font-size:' + see.size.toFixed(1) + 'px">' + see.names.map(function (x) { return '<span>' + esc(x) + '</span>'; }).join('') + '</b>' : '') +
      (see.told ? '<em>' + esc(o.word) + '</em>' : '') + (see.count ? '<small>' + (o.told ? '' : lock) + esc(o.count) + '</small>' : '') + (see.pic ? face(o, see.pic, photo) : '');
  }
  return { cut: cut, rows: rows, place: place, box: box, shape: shape, cell: cell, lay: lay, inside: inside };
})();

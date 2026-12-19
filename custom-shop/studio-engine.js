/* WHFL Studio Engine: real-time 3-layer client-side garment compositor ($0, 0ms).
 * Layer 1: substrate geometry warp (cap dome + center seam, mug cylinder, drape/weave).
 * Layer 2: real garment luminance, weave grain, and fold shadow transfer.
 * Layer 3: finish treatment (3D satin-stitch bevel/shadow, matte ink absorption, ceramic gloss).
 */
(function (global) {
  'use strict';

  var BOXES = {
    chest: {
      'left-chest': { x: 0.558, y: 0.335, w: 0.105, h: 0.105 },
      'full-front': { x: 0.558, y: 0.335, w: 0.105, h: 0.105 }
    },
    hoodie: {
      'left-chest': { x: 0.552, y: 0.365, w: 0.105, h: 0.105 },
      'full-front': { x: 0.375, y: 0.365, w: 0.25, h: 0.20 }
    },
    tee: {
      'left-chest': { x: 0.552, y: 0.295, w: 0.115, h: 0.115 },
      'full-front': { x: 0.34, y: 0.265, w: 0.32, h: 0.32 }
    },
    cap: {
      'left-chest': { x: 0.345, y: 0.305, w: 0.31, h: 0.21 },
      'full-front': { x: 0.345, y: 0.305, w: 0.31, h: 0.21 }
    },
    mug: {
      'left-chest': { x: 0.31, y: 0.388, w: 0.26, h: 0.26 },
      'full-front': { x: 0.31, y: 0.388, w: 0.26, h: 0.26 }
    },
    tote: {
      'left-chest': { x: 0.35, y: 0.47, w: 0.30, h: 0.28 },
      'full-front': { x: 0.35, y: 0.47, w: 0.30, h: 0.28 }
    }
  };

  function clamp(v, lo, hi) {
    return v < lo ? lo : (v > hi ? hi : v);
  }

  function luminance(r, g, b) {
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }

  function sampleBilinear(data, w, h, fx, fy) {
    if (fx < 0 || fy < 0 || fx > w - 1 || fy > h - 1) return [0, 0, 0, 0];
    var x0 = Math.floor(fx);
    var y0 = Math.floor(fy);
    var x1 = x0 < w - 1 ? x0 + 1 : x0;
    var y1 = y0 < h - 1 ? y0 + 1 : y0;
    var tx = fx - x0;
    var ty = fy - y0;
    var i00 = (y0 * w + x0) * 4;
    var i10 = (y0 * w + x1) * 4;
    var i01 = (y1 * w + x0) * 4;
    var i11 = (y1 * w + x1) * 4;
    var w00 = (1 - tx) * (1 - ty);
    var w10 = tx * (1 - ty);
    var w01 = (1 - tx) * ty;
    var w11 = tx * ty;
    return [
      data[i00] * w00 + data[i10] * w10 + data[i01] * w01 + data[i11] * w11,
      data[i00 + 1] * w00 + data[i10 + 1] * w10 + data[i01 + 1] * w01 + data[i11 + 1] * w11,
      data[i00 + 2] * w00 + data[i10 + 2] * w10 + data[i01 + 2] * w01 + data[i11 + 2] * w11,
      data[i00 + 3] * w00 + data[i10 + 3] * w10 + data[i01 + 3] * w01 + data[i11 + 3] * w11
    ];
  }

  function rasterizeLogo(logoImg, bw, bh, isDarkGarment) {
    var c = document.createElement('canvas');
    c.width = bw;
    c.height = bh;
    var ctx = c.getContext('2d');
    var iw = logoImg.naturalWidth || logoImg.width || bw;
    var ih = logoImg.naturalHeight || logoImg.height || bh;
    var scale = Math.min(bw / iw, bh / ih) * 0.96;
    var dw = Math.max(1, Math.round(iw * scale));
    var dh = Math.max(1, Math.round(ih * scale));
    var dx = Math.round((bw - dw) / 2);
    var dy = Math.round((bh - dh) / 2);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(logoImg, dx, dy, dw, dh);
    var id = ctx.getImageData(0, 0, bw, bh);
    // Auto-lift pure black/charcoal text ink on dark garments (like an embroidery shop swapping thread),
    // and remove solid near-white opaque box backgrounds when detected.
    if (isDarkGarment) {
      var d = id.data;
      var corners = [0, (bw - 1) * 4, ((bh - 1) * bw) * 4, (bh * bw - 1) * 4];
      var opaqueWhiteCorners = 0;
      for (var k = 0; k < corners.length; k += 1) {
        var idx = corners[k];
        if (d[idx + 3] > 210 && luminance(d[idx], d[idx + 1], d[idx + 2]) > 238) opaqueWhiteCorners += 1;
      }
      if (opaqueWhiteCorners >= 3) {
        for (var p = 0; p < d.length; p += 4) {
          var l = luminance(d[p], d[p + 1], d[p + 2]);
          if (l > 240 && Math.abs(d[p] - d[p + 1]) < 12 && Math.abs(d[p + 1] - d[p + 2]) < 12) {
            d[p + 3] = 0;
          } else if (l > 224 && Math.abs(d[p] - d[p + 1]) < 12) {
            d[p + 3] = Math.round(d[p + 3] * clamp((240 - l) / 16, 0, 1));
          }
        }
      }
      for (var q = 0; q < d.length; q += 4) {
        if (d[q + 3] < 24) continue;
        var qr = d[q], qg = d[q + 1], qb = d[q + 2];
        var ql = luminance(qr, qg, qb);
        var qChroma = Math.max(qr, qg, qb) - Math.min(qr, qg, qb);
        if (ql < 76 && qChroma < 26) {
          var lift = clamp((76 - ql) / 64, 0, 1);
          d[q] = Math.round(qr + (242 - qr) * lift);
          d[q + 1] = Math.round(qg + (240 - qg) * lift);
          d[q + 2] = Math.round(qb + (234 - qb) * lift);
        }
      }
      ctx.putImageData(id, 0, 0);
    }
    return ctx.getImageData(0, 0, bw, bh);
  }

  function renderMockup(canvas, blankImg, logoImg, opts) {
    if (!canvas || !blankImg || !(blankImg.naturalWidth || blankImg.width)) return false;
    opts = opts || {};
    var size = opts.size || 540;
    if (canvas.width !== size || canvas.height !== size) {
      canvas.width = size;
      canvas.height = size;
    }
    var ctx = canvas.getContext('2d', { willReadFrequently: true });
    ctx.clearRect(0, 0, size, size);
    ctx.drawImage(blankImg, 0, 0, size, size);

    if (!logoImg || !(logoImg.naturalWidth || logoImg.width)) return true;

    var kind = opts.kind || 'chest';
    var place = opts.place || 'left-chest';
    var tone = opts.tone || 'light';
    var isDark = tone === 'dark';
    var boxGroup = BOXES[kind] || BOXES.chest;
    var box = boxGroup[place] || boxGroup['left-chest'];

    var bx = Math.round(box.x * size);
    var by = Math.round(box.y * size);
    var bw = Math.max(24, Math.round(box.w * size));
    var bh = Math.max(24, Math.round(box.h * size));
    if (bx + bw > size) bw = size - bx;
    if (by + bh > size) bh = size - by;

    var bgData;
    var logoData;
    try {
      bgData = ctx.getImageData(bx, by, bw, bh);
      logoData = rasterizeLogo(logoImg, bw, bh, isDark);
    } catch (_err) {
      // Safe fallback if canvas becomes tainted by an external image
      ctx.save();
      ctx.globalAlpha = isDark ? 0.94 : 0.9;
      if (!isDark) ctx.globalCompositeOperation = 'multiply';
      ctx.drawImage(logoImg, bx, by, bw, bh);
      ctx.restore();
      return false;
    }

    var bgPx = bgData.data;
    var lgPx = logoData.data;
    var n = bw * bh;

    // Mean luminance of the target fabric patch (for texture/fold ratio)
    var lumArr = new Float32Array(n);
    var lumSum = 0;
    for (var i = 0; i < n; i += 1) {
      var o = i * 4;
      var L = luminance(bgPx[o], bgPx[o + 1], bgPx[o + 2]);
      lumArr[i] = L;
      lumSum += L;
    }
    var meanLum = Math.max(12, lumSum / n);

    var isEmbroidery = (kind === 'cap' || kind === 'chest' || (kind === 'hoodie' && place === 'left-chest'));
    var isTote = kind === 'tote';
    var isMug = kind === 'mug';
    var isTee = kind === 'tee' || (kind === 'hoodie' && place === 'full-front');

    // Temporary alpha buffer for crisp stitch bevel & micro drop shadow
    var warpedR = new Float32Array(n);
    var warpedG = new Float32Array(n);
    var warpedB = new Float32Array(n);
    var warpedA = new Float32Array(n);

    var seamShift = 0.024;
    var capCurv = 0.88;
    var capAsinNorm = Math.asin(capCurv);
    var mugCurv = 0.90;
    var mugAsinNorm = Math.asin(mugCurv);

    for (var py = 0; py < bh; py += 1) {
      var vn = py / (bh - 1 || 1);
      for (var px = 0; px < bw; px += 1) {
        var un = px / (bw - 1 || 1);
        var idx = py * bw + px;
        var dx = (un - 0.5) * 2; // -1..1

        // Layer 1: substrate geometry inverse mapping
        var su = un;
        var sv = vn;

        if (kind === 'cap') {
          su = 0.5 + 0.5 * (Math.asin(clamp(dx * capCurv, -0.99, 0.99)) / capAsinNorm);
          var domeArc = 0.052 * (dx * dx);
          var seamProfile = Math.exp(-Math.pow(dx / 0.048, 2));
          sv = vn - domeArc + seamShift * seamProfile;
        } else if (isMug) {
          su = 0.5 + 0.5 * (Math.asin(clamp(dx * mugCurv, -0.99, 0.99)) / mugAsinNorm);
          var mugArc = 0.036 * (dx * dx);
          sv = vn - mugArc;
        } else if (isTote) {
          su = un + 0.008 * Math.sin(vn * Math.PI * 1.6);
          sv = vn + 0.011 * Math.sin(un * Math.PI * 1.4);
        } else {
          // Subtle fold-driven pixel displacement from real garment luminance gradient
          var lx0 = px > 0 ? lumArr[idx - 1] : lumArr[idx];
          var lx1 = px < bw - 1 ? lumArr[idx + 1] : lumArr[idx];
          var ly0 = py > 0 ? lumArr[idx - bw] : lumArr[idx];
          var ly1 = py < bh - 1 ? lumArr[idx + bw] : lumArr[idx];
          var gradScale = 0.00045;
          su = un + (lx1 - lx0) * gradScale;
          sv = vn + (ly1 - ly0) * gradScale;
        }

        var sx = su * (bw - 1);
        var sy = sv * (bh - 1);
        var smp = sampleBilinear(lgPx, bw, bh, sx, sy);
        if (smp[3] < 4) continue;

        warpedR[idx] = smp[0];
        warpedG[idx] = smp[1];
        warpedB[idx] = smp[2];
        warpedA[idx] = smp[3] / 255;
      }
    }

    // Layer 2 & Layer 3: blend warped pixels with real fabric lighting, grain, and material finish
    var outData = ctx.createImageData(bw, bh);
    var out = outData.data;

    for (var y = 0; y < bh; y += 1) {
      var vNorm = y / (bh - 1 || 1);
      for (var x = 0; x < bw; x += 1) {
        var uNorm = x / (bw - 1 || 1);
        var k = y * bw + x;
        var o4 = k * 4;

        var br = bgPx[o4];
        var bg = bgPx[o4 + 1];
        var bb = bgPx[o4 + 2];

        var a = warpedA[k];

        // Embroidery micro-shadow cast slightly down-right onto underlying twill/fleece
        if (isEmbroidery && x >= 1 && y >= 1) {
          var shA = warpedA[(y - 1) * bw + (x - 1)];
          if (y >= 2) shA = Math.max(shA, warpedA[(y - 2) * bw + (x - 1)] * 0.65);
          if (shA > 0.08 && a < 0.96) {
            var shDark = shA * (kind === 'cap' ? 0.34 : 0.24) * (1 - a);
            br *= (1 - shDark);
            bg *= (1 - shDark);
            bb *= (1 - shDark);
          }
        }

        if (a <= 0.01) {
          out[o4] = Math.round(clamp(br, 0, 255));
          out[o4 + 1] = Math.round(clamp(bg, 0, 255));
          out[o4 + 2] = Math.round(clamp(bb, 0, 255));
          out[o4 + 3] = 255;
          continue;
        }

        var lr = warpedR[k];
        var lg = warpedG[k];
        var lb = warpedB[k];

        var ratio = lumArr[k] / meanLum;
        var dxx = (uNorm - 0.5) * 2;
        var lightMod = 1.0;

        if (kind === 'cap') {
          // Amplified twill texture + dome edge shading + real center seam shadow dip
          var capSeam = Math.exp(-Math.pow(dxx / 0.045, 2));
          var domeLight = 1.0 - 0.14 * (dxx * dxx) - 0.24 * capSeam;
          var twillTex = Math.pow(clamp(ratio, 0.52, 1.38), isDark ? 0.55 : 0.72);
          lightMod = domeLight * twillTex;
          // Raised satin-stitch top-left highlight & horizontal thread sheen
          var stitchSheen = 1.0 + 0.045 * Math.sin(y * 1.9 + x * 0.35);
          var nDown = y < bh - 1 ? warpedA[k + bw] : 0;
          var nUp = y > 0 ? warpedA[k - bw] : 0;
          var bevel = (nDown - nUp) * 14.0;
          lr = clamp(lr * lightMod * stitchSheen + bevel, 0, 255);
          lg = clamp(lg * lightMod * stitchSheen + bevel, 0, 255);
          lb = clamp(lb * lightMod * stitchSheen + bevel, 0, 255);
          a = clamp(a * 0.96, 0, 1);
        } else if (isTote) {
          // Strong canvas cross-hatch grain & soft matte ink absorption
          var texStrength = 1.45;
          var canvasMod = Math.pow(clamp(ratio, 0.55, 1.12), texStrength);
          var fiber = 0.96 + 0.04 * Math.sin(x * 1.55) * Math.sin(y * 1.55);
          // Multiply-style ink absorption so raw cotton peeks through ink
          var inkR = (lr * br) / 255;
          var inkG = (lg * bg) / 255;
          var inkB = (lb * bb) / 255;
          lr = clamp((lr * 0.52 + inkR * 0.48) * canvasMod * fiber, 0, 255);
          lg = clamp((lg * 0.52 + inkG * 0.48) * canvasMod * fiber, 0, 255);
          lb = clamp((lb * 0.52 + inkB * 0.48) * canvasMod * fiber, 0, 255);
          a = clamp(a * 0.88, 0, 1);
        } else if (isMug) {
          // Cylindrical shading + crisp vertical glossy ceramic reflection streak
          var cylShade = 1.0 - 0.16 * (dxx * dxx);
          lr = clamp(lr * cylShade * Math.pow(clamp(ratio, 0.78, 1.08), 0.65), 0, 255);
          lg = clamp(lg * cylShade * Math.pow(clamp(ratio, 0.78, 1.08), 0.65), 0, 255);
          lb = clamp(lb * cylShade * Math.pow(clamp(ratio, 0.78, 1.08), 0.65), 0, 255);
          // Softbox specular streak around u = 0.30..0.44
          var spec = Math.exp(-Math.pow((uNorm - 0.34) / 0.07, 2)) * (0.28 + 0.08 * (1 - vNorm));
          var specEdge = Math.exp(-Math.pow((uNorm - 0.76) / 0.04, 2)) * 0.10;
          var sheen = spec + specEdge;
          lr = clamp(lr + (255 - lr) * sheen, 0, 255);
          lg = clamp(lg + (255 - lg) * sheen, 0, 255);
          lb = clamp(lb + (255 - lb) * sheen, 0, 255);
          a = clamp(a * 0.94, 0, 1);
        } else if (isEmbroidery) {
          var knitMod = Math.pow(clamp(ratio, 0.58, 1.32), isDark ? 0.52 : 0.78);
          var sheenE = 1.0 + 0.04 * Math.sin(y * 2.1);
          var bDown = y < bh - 1 ? warpedA[k + bw] : 0;
          var bUp = y > 0 ? warpedA[k - bw] : 0;
          var bev = (bDown - bUp) * 12.0;
          lr = clamp(lr * knitMod * sheenE + bev, 0, 255);
          lg = clamp(lg * knitMod * sheenE + bev, 0, 255);
          lb = clamp(lb * knitMod * sheenE + bev, 0, 255);
          a = clamp(a * 0.96, 0, 1);
        } else if (isTee) {
          var foldMod = Math.pow(clamp(ratio, 0.58, 1.24), isDark ? 0.62 : 1.12);
          if (!isDark) {
            var mR = (lr * br) / 255;
            var mG = (lg * bg) / 255;
            var mB = (lb * bb) / 255;
            lr = clamp((lr * 0.45 + mR * 0.55) * foldMod, 0, 255);
            lg = clamp((lg * 0.45 + mG * 0.55) * foldMod, 0, 255);
            lb = clamp((lb * 0.45 + mB * 0.55) * foldMod, 0, 255);
            a = clamp(a * 0.91, 0, 1);
          } else {
            lr = clamp(lr * foldMod, 0, 255);
            lg = clamp(lg * foldMod, 0, 255);
            lb = clamp(lb * foldMod, 0, 255);
            a = clamp(a * 0.94, 0, 1);
          }
        }

        out[o4] = Math.round(br * (1 - a) + lr * a);
        out[o4 + 1] = Math.round(bg * (1 - a) + lg * a);
        out[o4 + 2] = Math.round(bb * (1 - a) + lb * a);
        out[o4 + 3] = 255;
      }
    }

    ctx.putImageData(outData, bx, by);
    return true;
  }

  global.WHFLStudio = {
    renderMockup: renderMockup,
    BOXES: BOXES
  };
})(window);

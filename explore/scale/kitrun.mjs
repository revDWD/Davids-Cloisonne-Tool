var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __require = /* @__PURE__ */ ((x) => typeof require !== "undefined" ? require : typeof Proxy !== "undefined" ? new Proxy(x, {
  get: (a2, b2) => (typeof require !== "undefined" ? require : a2)[b2]
}) : x)(function(x) {
  if (typeof require !== "undefined") return require.apply(this, arguments);
  throw Error('Dynamic require of "' + x + '" is not supported');
});
var __commonJS = (cb, mod) => function __require2() {
  return mod || (0, cb[__getOwnPropNames(cb)[0]])((mod = { exports: {} }).exports, mod), mod.exports;
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key2 of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key2) && key2 !== except)
        __defProp(to, key2, { get: () => from[key2], enumerable: !(desc = __getOwnPropDesc(from, key2)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));

// ../../../../../../../home/user/pokecloisonne_v2/web/node_modules/fflate/lib/node-worker.cjs
var require_node_worker = __commonJS({
  "../../../../../../../home/user/pokecloisonne_v2/web/node_modules/fflate/lib/node-worker.cjs"(exports) {
    "use strict";
    var _a;
    var Worker;
    var isMarkedAsUntransferable;
    var workerAdd = ";var __w=require('worker_threads');__w.parentPort.on('message',function(m){onmessage({data:m})}),postMessage=function(m,t){__w.parentPort.postMessage(m,t)},close=process.exit;self=global";
    try {
      _a = __require("worker_threads"), Worker = _a.Worker, isMarkedAsUntransferable = _a.isMarkedAsUntransferable;
    } catch (e2) {
    }
    exports.default = Worker ? function(c2, _, msg, transfer, cb) {
      var done = false;
      var w = new Worker(c2 + workerAdd, { eval: true }).on("error", function(e2) {
        return cb(e2, null);
      }).on("message", function(m) {
        return cb(null, m);
      }).on("exit", function(c3) {
        if (c3 && !done)
          cb(new Error("exited with code " + c3), null);
      });
      if (isMarkedAsUntransferable)
        transfer = transfer.filter(function(t2) {
          return !isMarkedAsUntransferable(t2);
        });
      w.postMessage(msg, transfer);
      w.terminate = function() {
        done = true;
        return Worker.prototype.terminate.call(w);
      };
      return w;
    } : function(_, __, ___, ____, cb) {
      setImmediate(function() {
        return cb(new Error("async operations unsupported - update to Node 12+ (or Node 10-11 with the --experimental-worker CLI flag)"), null);
      });
      var NOP = function() {
      };
      return {
        terminate: NOP,
        postMessage: NOP
      };
    };
  }
});

// ../../../../../../../home/user/pokecloisonne_v2/web/node_modules/fflate/lib/index.cjs
var require_lib = __commonJS({
  "../../../../../../../home/user/pokecloisonne_v2/web/node_modules/fflate/lib/index.cjs"(exports) {
    "use strict";
    exports.deflate = deflate;
    exports.deflateSync = deflateSync;
    exports.inflate = inflate;
    exports.inflateSync = inflateSync;
    exports.gzip = gzip;
    exports.compress = gzip;
    exports.gzipSync = gzipSync;
    exports.compressSync = gzipSync;
    exports.gunzip = gunzip;
    exports.gunzipSync = gunzipSync;
    exports.zlib = zlib;
    exports.zlibSync = zlibSync;
    exports.unzlib = unzlib;
    exports.unzlibSync = unzlibSync;
    exports.gzip = gzip;
    exports.compress = gzip;
    exports.decompress = decompress;
    exports.decompressSync = decompressSync;
    exports.strToU8 = strToU82;
    exports.strFromU8 = strFromU8;
    exports.zip = zip2;
    exports.zipSync = zipSync2;
    exports.unzip = unzip;
    exports.unzipSync = unzipSync;
    var node_worker_1 = require_node_worker();
    var u8 = Uint8Array;
    var u16 = Uint16Array;
    var i32 = Int32Array;
    var fleb = new u8([
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      0,
      1,
      1,
      1,
      1,
      2,
      2,
      2,
      2,
      3,
      3,
      3,
      3,
      4,
      4,
      4,
      4,
      5,
      5,
      5,
      5,
      0,
      /* unused */
      0,
      0,
      /* impossible */
      0
    ]);
    var fdeb = new u8([
      0,
      0,
      0,
      0,
      1,
      1,
      2,
      2,
      3,
      3,
      4,
      4,
      5,
      5,
      6,
      6,
      7,
      7,
      8,
      8,
      9,
      9,
      10,
      10,
      11,
      11,
      12,
      12,
      13,
      13,
      /* unused */
      0,
      0
    ]);
    var clim = new u8([16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15]);
    var freb = function(eb, start) {
      var b3 = new u16(31);
      for (var i2 = 0; i2 < 31; ++i2) {
        b3[i2] = start += 1 << eb[i2 - 1];
      }
      var r = new i32(b3[30]);
      for (var i2 = 1; i2 < 30; ++i2) {
        for (var j = b3[i2]; j < b3[i2 + 1]; ++j) {
          r[j] = j - b3[i2] << 5 | i2;
        }
      }
      return { b: b3, r };
    };
    var _a = freb(fleb, 2);
    var fl = _a.b;
    var revfl = _a.r;
    fl[28] = 258, revfl[258] = 28;
    var _b = freb(fdeb, 0);
    var fd = _b.b;
    var revfd = _b.r;
    var rev = new u16(32768);
    for (i = 0; i < 32768; ++i) {
      x = (i & 43690) >> 1 | (i & 21845) << 1;
      x = (x & 52428) >> 2 | (x & 13107) << 2;
      x = (x & 61680) >> 4 | (x & 3855) << 4;
      rev[i] = ((x & 65280) >> 8 | (x & 255) << 8) >> 1;
    }
    var x;
    var i;
    var hMap = (function(cd, mb, r) {
      var s2 = cd.length;
      var i2 = 0;
      var l = new u16(mb);
      for (; i2 < s2; ++i2) {
        if (cd[i2])
          ++l[cd[i2] - 1];
      }
      var le = new u16(mb);
      for (i2 = 1; i2 < mb; ++i2) {
        le[i2] = le[i2 - 1] + l[i2 - 1] << 1;
      }
      var co;
      if (r) {
        co = new u16(1 << mb);
        var rvb = 15 - mb;
        for (i2 = 0; i2 < s2; ++i2) {
          if (cd[i2]) {
            var sv = i2 << 4 | cd[i2];
            var r_1 = mb - cd[i2];
            var v = le[cd[i2] - 1]++ << r_1;
            for (var m = v | (1 << r_1) - 1; v <= m; ++v) {
              co[rev[v] >> rvb] = sv;
            }
          }
        }
      } else {
        co = new u16(s2);
        for (i2 = 0; i2 < s2; ++i2) {
          if (cd[i2]) {
            co[i2] = rev[le[cd[i2] - 1]++] >> 15 - cd[i2];
          }
        }
      }
      return co;
    });
    var flt = new u8(288);
    for (i = 0; i < 144; ++i)
      flt[i] = 8;
    var i;
    for (i = 144; i < 256; ++i)
      flt[i] = 9;
    var i;
    for (i = 256; i < 280; ++i)
      flt[i] = 7;
    var i;
    for (i = 280; i < 288; ++i)
      flt[i] = 8;
    var i;
    var fdt = new u8(32);
    for (i = 0; i < 32; ++i)
      fdt[i] = 5;
    var i;
    var flm = /* @__PURE__ */ hMap(flt, 9, 0);
    var flrm = /* @__PURE__ */ hMap(flt, 9, 1);
    var fdm = /* @__PURE__ */ hMap(fdt, 5, 0);
    var fdrm = /* @__PURE__ */ hMap(fdt, 5, 1);
    var max = function(a2) {
      var m = a2[0];
      for (var i2 = 1; i2 < a2.length; ++i2) {
        if (a2[i2] > m)
          m = a2[i2];
      }
      return m;
    };
    var bits = function(d2, p, m) {
      var o = p / 8 | 0;
      return (d2[o] | d2[o + 1] << 8) >> (p & 7) & m;
    };
    var bits16 = function(d2, p) {
      var o = p / 8 | 0;
      return (d2[o] | d2[o + 1] << 8 | d2[o + 2] << 16) >> (p & 7);
    };
    var shft = function(p) {
      return (p + 7) / 8 | 0;
    };
    var slc = function(v, s2, e2) {
      if (s2 == null || s2 < 0)
        s2 = 0;
      if (e2 == null || e2 > v.length)
        e2 = v.length;
      return new u8(v.subarray(s2, e2));
    };
    exports.FlateErrorCode = {
      UnexpectedEOF: 0,
      InvalidBlockType: 1,
      InvalidLengthLiteral: 2,
      InvalidDistance: 3,
      StreamFinished: 4,
      NoStreamHandler: 5,
      InvalidHeader: 6,
      NoCallback: 7,
      InvalidUTF8: 8,
      ExtraFieldTooLong: 9,
      InvalidDate: 10,
      FilenameTooLong: 11,
      StreamFinishing: 12,
      InvalidZipData: 13,
      UnknownCompressionMethod: 14
    };
    var ec = [
      "unexpected EOF",
      "invalid block type",
      "invalid length/literal",
      "invalid distance",
      "stream finished",
      "no stream handler",
      ,
      // determined by compression function
      "no callback",
      "invalid UTF-8 data",
      "extra field too long",
      "date not in range 1980-2099",
      "filename too long",
      "stream finishing",
      "invalid zip data"
      // determined by unknown compression method
    ];
    var err = function(ind, msg, nt) {
      var e2 = new Error(msg || ec[ind]);
      e2.code = ind;
      if (Error.captureStackTrace)
        Error.captureStackTrace(e2, err);
      if (!nt)
        throw e2;
      return e2;
    };
    var inflt = function(dat, st, buf, dict) {
      var sl = dat.length, dl = dict ? dict.length : 0;
      if (!sl || st.f && !st.l)
        return buf || new u8(0);
      var noBuf = !buf;
      var resize = noBuf || st.i != 2;
      var noSt = st.i;
      if (noBuf)
        buf = new u8(sl * 3);
      var cbuf = function(l2) {
        var bl = buf.length;
        if (l2 > bl) {
          var nbuf = new u8(Math.max(bl * 2, l2));
          nbuf.set(buf);
          buf = nbuf;
        }
      };
      var final = st.f || 0, pos = st.p || 0, bt = st.b || 0, lm = st.l, dm = st.d, lbt = st.m, dbt = st.n;
      var tbts = sl * 8;
      do {
        if (!lm) {
          final = bits(dat, pos, 1);
          var type = bits(dat, pos + 1, 3);
          pos += 3;
          if (!type) {
            var s2 = shft(pos) + 4, l = dat[s2 - 4] | dat[s2 - 3] << 8, t2 = s2 + l;
            if (t2 > sl) {
              if (noSt)
                err(0);
              break;
            }
            if (resize)
              cbuf(bt + l);
            buf.set(dat.subarray(s2, t2), bt);
            st.b = bt += l, st.p = pos = t2 * 8, st.f = final;
            continue;
          } else if (type == 1)
            lm = flrm, dm = fdrm, lbt = 9, dbt = 5;
          else if (type == 2) {
            var hLit = bits(dat, pos, 31) + 257, hcLen = bits(dat, pos + 10, 15) + 4;
            var tl = hLit + bits(dat, pos + 5, 31) + 1;
            pos += 14;
            var ldt = new u8(tl);
            var clt = new u8(19);
            for (var i2 = 0; i2 < hcLen; ++i2) {
              clt[clim[i2]] = bits(dat, pos + i2 * 3, 7);
            }
            pos += hcLen * 3;
            var clb = max(clt), clbmsk = (1 << clb) - 1;
            var clm = hMap(clt, clb, 1);
            for (var i2 = 0; i2 < tl; ) {
              var r = clm[bits(dat, pos, clbmsk)];
              pos += r & 15;
              var s2 = r >> 4;
              if (s2 < 16) {
                ldt[i2++] = s2;
              } else {
                var c2 = 0, n = 0;
                if (s2 == 16)
                  n = 3 + bits(dat, pos, 3), pos += 2, c2 = ldt[i2 - 1];
                else if (s2 == 17)
                  n = 3 + bits(dat, pos, 7), pos += 3;
                else if (s2 == 18)
                  n = 11 + bits(dat, pos, 127), pos += 7;
                while (n--)
                  ldt[i2++] = c2;
              }
            }
            var lt = ldt.subarray(0, hLit), dt = ldt.subarray(hLit);
            lbt = max(lt);
            dbt = max(dt);
            lm = hMap(lt, lbt, 1);
            dm = hMap(dt, dbt, 1);
          } else
            err(1);
          if (pos > tbts) {
            if (noSt)
              err(0);
            break;
          }
        }
        if (resize)
          cbuf(bt + 131072);
        var lms = (1 << lbt) - 1, dms = (1 << dbt) - 1;
        var lpos = pos;
        for (; ; lpos = pos) {
          var c2 = lm[bits16(dat, pos) & lms], sym = c2 >> 4;
          pos += c2 & 15;
          if (pos > tbts) {
            if (noSt)
              err(0);
            break;
          }
          if (!c2)
            err(2);
          if (sym < 256)
            buf[bt++] = sym;
          else if (sym == 256) {
            lpos = pos, lm = null;
            break;
          } else {
            var add = sym - 254;
            if (sym > 264) {
              var i2 = sym - 257, b3 = fleb[i2];
              add = bits(dat, pos, (1 << b3) - 1) + fl[i2];
              pos += b3;
            }
            var d2 = dm[bits16(dat, pos) & dms], dsym = d2 >> 4;
            if (!d2)
              err(3);
            pos += d2 & 15;
            var dt = fd[dsym];
            if (dsym > 3) {
              var b3 = fdeb[dsym];
              dt += bits16(dat, pos) & (1 << b3) - 1, pos += b3;
            }
            if (pos > tbts) {
              if (noSt)
                err(0);
              break;
            }
            if (resize)
              cbuf(bt + 131072);
            var end = bt + add;
            if (bt < dt) {
              var shift = dl - dt, dend = Math.min(dt, end);
              if (shift + bt < 0)
                err(3);
              for (; bt < dend; ++bt)
                buf[bt] = dict[shift + bt];
            }
            for (; bt < end; ++bt)
              buf[bt] = buf[bt - dt];
          }
        }
        st.l = lm, st.p = lpos, st.b = bt, st.f = final;
        if (lm)
          final = 1, st.m = lbt, st.d = dm, st.n = dbt;
      } while (!final);
      return bt != buf.length && noBuf ? slc(buf, 0, bt) : buf.subarray(0, bt);
    };
    var wbits = function(d2, p, v) {
      v <<= p & 7;
      var o = p / 8 | 0;
      d2[o] |= v;
      d2[o + 1] |= v >> 8;
    };
    var wbits16 = function(d2, p, v) {
      v <<= p & 7;
      var o = p / 8 | 0;
      d2[o] |= v;
      d2[o + 1] |= v >> 8;
      d2[o + 2] |= v >> 16;
    };
    var hTree = function(d2, mb) {
      var t2 = [];
      for (var i2 = 0; i2 < d2.length; ++i2) {
        if (d2[i2])
          t2.push({ s: i2, f: d2[i2] });
      }
      var s2 = t2.length;
      var t22 = t2.slice();
      if (!s2)
        return { t: et, l: 0 };
      if (s2 == 1) {
        var v = new u8(t2[0].s + 1);
        v[t2[0].s] = 1;
        return { t: v, l: 1 };
      }
      t2.sort(function(a2, b3) {
        return a2.f - b3.f;
      });
      t2.push({ s: -1, f: 25001 });
      var l = t2[0], r = t2[1], i0 = 0, i1 = 1, i22 = 2;
      t2[0] = { s: -1, f: l.f + r.f, l, r };
      while (i1 != s2 - 1) {
        l = t2[t2[i0].f < t2[i22].f ? i0++ : i22++];
        r = t2[i0 != i1 && t2[i0].f < t2[i22].f ? i0++ : i22++];
        t2[i1++] = { s: -1, f: l.f + r.f, l, r };
      }
      var maxSym = t22[0].s;
      for (var i2 = 1; i2 < s2; ++i2) {
        if (t22[i2].s > maxSym)
          maxSym = t22[i2].s;
      }
      var tr = new u16(maxSym + 1);
      var mbt = ln(t2[i1 - 1], tr, 0);
      if (mbt > mb) {
        var i2 = 0, dt = 0;
        var lft = mbt - mb, cst = 1 << lft;
        t22.sort(function(a2, b3) {
          return tr[b3.s] - tr[a2.s] || a2.f - b3.f;
        });
        for (; i2 < s2; ++i2) {
          var i2_1 = t22[i2].s;
          if (tr[i2_1] > mb) {
            dt += cst - (1 << mbt - tr[i2_1]);
            tr[i2_1] = mb;
          } else
            break;
        }
        dt >>= lft;
        while (dt > 0) {
          var i2_2 = t22[i2].s;
          if (tr[i2_2] < mb)
            dt -= 1 << mb - tr[i2_2]++ - 1;
          else
            ++i2;
        }
        for (; i2 >= 0 && dt; --i2) {
          var i2_3 = t22[i2].s;
          if (tr[i2_3] == mb) {
            --tr[i2_3];
            ++dt;
          }
        }
        mbt = mb;
      }
      return { t: new u8(tr), l: mbt };
    };
    var ln = function(n, l, d2) {
      return n.s == -1 ? Math.max(ln(n.l, l, d2 + 1), ln(n.r, l, d2 + 1)) : l[n.s] = d2;
    };
    var lc = function(c2) {
      var s2 = c2.length;
      while (s2 && !c2[--s2])
        ;
      var cl2 = new u16(++s2);
      var cli = 0, cln = c2[0], cls = 1;
      var w = function(v) {
        cl2[cli++] = v;
      };
      for (var i2 = 1; i2 <= s2; ++i2) {
        if (c2[i2] == cln && i2 != s2)
          ++cls;
        else {
          if (!cln && cls > 2) {
            for (; cls > 138; cls -= 138)
              w(32754);
            if (cls > 2) {
              w(cls > 10 ? cls - 11 << 5 | 28690 : cls - 3 << 5 | 12305);
              cls = 0;
            }
          } else if (cls > 3) {
            w(cln), --cls;
            for (; cls > 6; cls -= 6)
              w(8304);
            if (cls > 2)
              w(cls - 3 << 5 | 8208), cls = 0;
          }
          while (cls--)
            w(cln);
          cls = 1;
          cln = c2[i2];
        }
      }
      return { c: cl2.subarray(0, cli), n: s2 };
    };
    var clen = function(cf, cl2) {
      var l = 0;
      for (var i2 = 0; i2 < cl2.length; ++i2)
        l += cf[i2] * cl2[i2];
      return l;
    };
    var wfblk = function(out2, pos, dat) {
      var s2 = dat.length;
      var o = shft(pos + 2);
      out2[o] = s2 & 255;
      out2[o + 1] = s2 >> 8;
      out2[o + 2] = out2[o] ^ 255;
      out2[o + 3] = out2[o + 1] ^ 255;
      for (var i2 = 0; i2 < s2; ++i2)
        out2[o + i2 + 4] = dat[i2];
      return (o + 4 + s2) * 8;
    };
    var wblk = function(dat, out2, final, syms, lf, df, eb, li, bs, bl, p) {
      wbits(out2, p++, final);
      ++lf[256];
      var _a2 = hTree(lf, 15), dlt = _a2.t, mlb = _a2.l;
      var _b2 = hTree(df, 15), ddt = _b2.t, mdb = _b2.l;
      var _c = lc(dlt), lclt = _c.c, nlc = _c.n;
      var _d = lc(ddt), lcdt = _d.c, ndc = _d.n;
      var lcfreq = new u16(19);
      for (var i2 = 0; i2 < lclt.length; ++i2)
        ++lcfreq[lclt[i2] & 31];
      for (var i2 = 0; i2 < lcdt.length; ++i2)
        ++lcfreq[lcdt[i2] & 31];
      var _e = hTree(lcfreq, 7), lct = _e.t, mlcb = _e.l;
      var nlcc = 19;
      for (; nlcc > 4 && !lct[clim[nlcc - 1]]; --nlcc)
        ;
      var flen = bl + 5 << 3;
      var ftlen = clen(lf, flt) + clen(df, fdt) + eb;
      var dtlen = clen(lf, dlt) + clen(df, ddt) + eb + 14 + 3 * nlcc + clen(lcfreq, lct) + 2 * lcfreq[16] + 3 * lcfreq[17] + 7 * lcfreq[18];
      if (bs >= 0 && flen <= ftlen && flen <= dtlen)
        return wfblk(out2, p, dat.subarray(bs, bs + bl));
      var lm, ll, dm, dl;
      wbits(out2, p, 1 + (dtlen < ftlen)), p += 2;
      if (dtlen < ftlen) {
        lm = hMap(dlt, mlb, 0), ll = dlt, dm = hMap(ddt, mdb, 0), dl = ddt;
        var llm = hMap(lct, mlcb, 0);
        wbits(out2, p, nlc - 257);
        wbits(out2, p + 5, ndc - 1);
        wbits(out2, p + 10, nlcc - 4);
        p += 14;
        for (var i2 = 0; i2 < nlcc; ++i2)
          wbits(out2, p + 3 * i2, lct[clim[i2]]);
        p += 3 * nlcc;
        var lcts = [lclt, lcdt];
        for (var it = 0; it < 2; ++it) {
          var clct = lcts[it];
          for (var i2 = 0; i2 < clct.length; ++i2) {
            var len2 = clct[i2] & 31;
            wbits(out2, p, llm[len2]), p += lct[len2];
            if (len2 > 15)
              wbits(out2, p, clct[i2] >> 5 & 127), p += clct[i2] >> 12;
          }
        }
      } else {
        lm = flm, ll = flt, dm = fdm, dl = fdt;
      }
      for (var i2 = 0; i2 < li; ++i2) {
        var sym = syms[i2];
        if (sym > 255) {
          var len2 = sym >> 18 & 31;
          wbits16(out2, p, lm[len2 + 257]), p += ll[len2 + 257];
          if (len2 > 7)
            wbits(out2, p, sym >> 23 & 31), p += fleb[len2];
          var dst = sym & 31;
          wbits16(out2, p, dm[dst]), p += dl[dst];
          if (dst > 3)
            wbits16(out2, p, sym >> 5 & 8191), p += fdeb[dst];
        } else {
          wbits16(out2, p, lm[sym]), p += ll[sym];
        }
      }
      wbits16(out2, p, lm[256]);
      return p + ll[256];
    };
    var deo = /* @__PURE__ */ new i32([65540, 131080, 131088, 131104, 262176, 1048704, 1048832, 2114560, 2117632]);
    var et = /* @__PURE__ */ new u8(0);
    var dflt = function(dat, lvl, plvl, pre, post, st) {
      var s2 = st.z || dat.length;
      var o = new u8(pre + s2 + 5 * (1 + Math.ceil(s2 / 7e3)) + post);
      var w = o.subarray(pre, o.length - post);
      var lst = st.l;
      var pos = (st.r || 0) & 7;
      if (lvl) {
        if (pos)
          w[0] = st.r >> 3;
        var opt = deo[lvl - 1];
        var n = opt >> 13, c2 = opt & 8191;
        var msk_1 = (1 << plvl) - 1;
        var prev = st.p || new u16(32768), head = st.h || new u16(msk_1 + 1);
        var bs1_1 = Math.ceil(plvl / 3), bs2_1 = 2 * bs1_1;
        var hsh = function(i3) {
          return (dat[i3] ^ dat[i3 + 1] << bs1_1 ^ dat[i3 + 2] << bs2_1) & msk_1;
        };
        var syms = new i32(25e3);
        var lf = new u16(288), df = new u16(32);
        var lc_1 = 0, eb = 0, i2 = st.i || 0, li = 0, wi = st.w || 0, bs = 0;
        for (; i2 + 2 < s2; ++i2) {
          var hv = hsh(i2);
          var imod = i2 & 32767, pimod = head[hv];
          prev[imod] = pimod;
          head[hv] = imod;
          if (wi <= i2) {
            var rem = s2 - i2;
            if ((lc_1 > 7e3 || li > 24576) && (rem > 423 || !lst)) {
              pos = wblk(dat, w, 0, syms, lf, df, eb, li, bs, i2 - bs, pos);
              li = lc_1 = eb = 0, bs = i2;
              for (var j = 0; j < 286; ++j)
                lf[j] = 0;
              for (var j = 0; j < 30; ++j)
                df[j] = 0;
            }
            var l = 2, d2 = 0, ch_1 = c2, dif = imod - pimod & 32767;
            if (rem > 2 && hv == hsh(i2 - dif)) {
              var maxn = Math.min(n, rem) - 1;
              var maxd = Math.min(32767, i2);
              var ml = Math.min(258, rem);
              while (dif <= maxd && --ch_1 && imod != pimod) {
                if (dat[i2 + l] == dat[i2 + l - dif]) {
                  var nl = 0;
                  for (; nl < ml && dat[i2 + nl] == dat[i2 + nl - dif]; ++nl)
                    ;
                  if (nl > l) {
                    l = nl, d2 = dif;
                    if (nl > maxn)
                      break;
                    var mmd = Math.min(dif, nl - 2);
                    var md = 0;
                    for (var j = 0; j < mmd; ++j) {
                      var ti = i2 - dif + j & 32767;
                      var pti = prev[ti];
                      var cd = ti - pti & 32767;
                      if (cd > md)
                        md = cd, pimod = ti;
                    }
                  }
                }
                imod = pimod, pimod = prev[imod];
                dif += imod - pimod & 32767;
              }
            }
            if (d2) {
              syms[li++] = 268435456 | revfl[l] << 18 | revfd[d2];
              var lin = revfl[l] & 31, din = revfd[d2] & 31;
              eb += fleb[lin] + fdeb[din];
              ++lf[257 + lin];
              ++df[din];
              wi = i2 + l;
              ++lc_1;
            } else {
              syms[li++] = dat[i2];
              ++lf[dat[i2]];
            }
          }
        }
        for (i2 = Math.max(i2, wi); i2 < s2; ++i2) {
          syms[li++] = dat[i2];
          ++lf[dat[i2]];
        }
        pos = wblk(dat, w, lst, syms, lf, df, eb, li, bs, i2 - bs, pos);
        if (!lst) {
          st.r = pos & 7 | w[pos / 8 | 0] << 3;
          pos -= 7;
          st.h = head, st.p = prev, st.i = i2, st.w = wi;
        }
      } else {
        for (var i2 = st.w || 0; i2 < s2 + lst; i2 += 65535) {
          var e2 = i2 + 65535;
          if (e2 >= s2) {
            w[pos / 8 | 0] = lst;
            e2 = s2;
          }
          pos = wfblk(w, pos + 1, dat.subarray(i2, e2));
        }
        st.i = s2;
      }
      return slc(o, 0, pre + shft(pos) + post);
    };
    var crct = /* @__PURE__ */ (function() {
      var t2 = new Int32Array(256);
      for (var i2 = 0; i2 < 256; ++i2) {
        var c2 = i2, k = 9;
        while (--k)
          c2 = (c2 & 1 && -306674912) ^ c2 >>> 1;
        t2[i2] = c2;
      }
      return t2;
    })();
    var crc = function() {
      var c2 = -1;
      return {
        p: function(d2) {
          var cr = c2;
          for (var i2 = 0; i2 < d2.length; ++i2)
            cr = crct[cr & 255 ^ d2[i2]] ^ cr >>> 8;
          c2 = cr;
        },
        d: function() {
          return ~c2;
        }
      };
    };
    var adler = function() {
      var a2 = 1, b3 = 0;
      return {
        p: function(d2) {
          var n = a2, m = b3;
          var l = d2.length | 0;
          for (var i2 = 0; i2 != l; ) {
            var e2 = Math.min(i2 + 2655, l);
            for (; i2 < e2; ++i2)
              m += n += d2[i2];
            n = (n & 65535) + 15 * (n >> 16), m = (m & 65535) + 15 * (m >> 16);
          }
          a2 = n, b3 = m;
        },
        d: function() {
          a2 %= 65521, b3 %= 65521;
          return (a2 & 255) << 24 | (a2 & 65280) << 8 | (b3 & 255) << 8 | b3 >> 8;
        }
      };
    };
    var dopt = function(dat, opt, pre, post, st) {
      if (!st) {
        st = { l: 1 };
        if (opt.dictionary) {
          var dict = opt.dictionary.subarray(-32768);
          var newDat = new u8(dict.length + dat.length);
          newDat.set(dict);
          newDat.set(dat, dict.length);
          dat = newDat;
          st.w = dict.length;
        }
      }
      return dflt(dat, opt.level == null ? 6 : opt.level, opt.mem == null ? st.l ? Math.ceil(Math.max(8, Math.min(13, Math.log(dat.length))) * 1.5) : 20 : 12 + opt.mem, pre, post, st);
    };
    var mrg = function(a2, b3) {
      var o = {};
      for (var k in a2)
        o[k] = a2[k];
      for (var k in b3)
        o[k] = b3[k];
      return o;
    };
    var wcln = function(fn, fnStr, td2) {
      var dt = fn();
      var st = fn.toString();
      var ks = st.slice(st.indexOf("[") + 1, st.lastIndexOf("]")).replace(/\s+/g, "").split(",");
      for (var i2 = 0; i2 < dt.length; ++i2) {
        var v = dt[i2], k = ks[i2];
        if (typeof v == "function") {
          fnStr += ";" + k + "=";
          var st_1 = v.toString();
          if (v.prototype) {
            if (st_1.indexOf("[native code]") != -1) {
              var spInd = st_1.indexOf(" ", 8) + 1;
              fnStr += st_1.slice(spInd, st_1.indexOf("(", spInd));
            } else {
              fnStr += st_1;
              for (var t2 in v.prototype)
                fnStr += ";" + k + ".prototype." + t2 + "=" + v.prototype[t2].toString();
            }
          } else
            fnStr += st_1;
        } else
          td2[k] = v;
      }
      return fnStr;
    };
    var ch = [];
    var cbfs = function(v) {
      var tl = [];
      for (var k in v) {
        if (v[k].buffer) {
          tl.push((v[k] = new v[k].constructor(v[k])).buffer);
        }
      }
      return tl;
    };
    var wrkr = function(fns, init, id, cb) {
      if (!ch[id]) {
        var fnStr = "", td_1 = {}, m = fns.length - 1;
        for (var i2 = 0; i2 < m; ++i2)
          fnStr = wcln(fns[i2], fnStr, td_1);
        ch[id] = { c: wcln(fns[m], fnStr, td_1), e: td_1 };
      }
      var td2 = mrg({}, ch[id].e);
      return (0, node_worker_1.default)(ch[id].c + ";onmessage=function(e){for(var k in e.data)self[k]=e.data[k];onmessage=" + init.toString() + "}", id, td2, cbfs(td2), cb);
    };
    var bInflt = function() {
      return [u8, u16, i32, fleb, fdeb, clim, fl, fd, flrm, fdrm, rev, ec, hMap, max, bits, bits16, shft, slc, err, inflt, inflateSync, pbf, gopt];
    };
    var bDflt = function() {
      return [u8, u16, i32, fleb, fdeb, clim, revfl, revfd, flm, flt, fdm, fdt, rev, deo, et, hMap, wbits, wbits16, hTree, ln, lc, clen, wfblk, wblk, shft, slc, dflt, dopt, deflateSync, pbf];
    };
    var gze = function() {
      return [gzh, gzhl, wbytes, crc, crct];
    };
    var guze = function() {
      return [gzs, gzl];
    };
    var zle = function() {
      return [zlh, wbytes, adler];
    };
    var zule = function() {
      return [zls];
    };
    var pbf = function(msg) {
      return postMessage(msg, [msg.buffer]);
    };
    var gopt = function(o) {
      return o && {
        out: o.size && new u8(o.size),
        dictionary: o.dictionary
      };
    };
    var cbify = function(dat, opts, fns, init, id, cb) {
      var w = wrkr(fns, init, id, function(err2, dat2) {
        w.terminate();
        cb(err2, dat2);
      });
      w.postMessage([dat, opts], opts.consume ? [dat.buffer] : []);
      return function() {
        w.terminate();
      };
    };
    var astrm = function(strm) {
      strm.ondata = function(dat, final) {
        return postMessage([dat, final], [dat.buffer]);
      };
      return function(ev) {
        if (ev.data[0]) {
          strm.push(ev.data[0], ev.data[1]);
          postMessage([ev.data[0].length]);
        } else
          strm.flush(ev.data[1]);
      };
    };
    var astrmify = function(fns, strm, opts, init, id, flush, ext) {
      var t2;
      var w = wrkr(fns, init, id, function(err2, dat) {
        if (err2)
          w.terminate(), strm.ondata.call(strm, err2);
        else if (!Array.isArray(dat))
          ext(dat);
        else if (dat.length == 1) {
          strm.queuedSize -= dat[0];
          if (strm.ondrain)
            strm.ondrain(dat[0]);
        } else {
          if (dat[1])
            w.terminate();
          strm.ondata.call(strm, err2, dat[0], dat[1]);
        }
      });
      w.postMessage(opts);
      strm.queuedSize = 0;
      strm.push = function(d2, f3) {
        if (!strm.ondata)
          err(5);
        if (t2)
          strm.ondata(err(4, 0, 1), null, !!f3);
        strm.queuedSize += d2.length;
        w.postMessage([d2, t2 = f3], d2.buffer instanceof ArrayBuffer ? [d2.buffer] : []);
      };
      strm.terminate = function() {
        w.terminate();
      };
      if (flush) {
        strm.flush = function(sync) {
          w.postMessage([0, sync]);
        };
      }
    };
    var b2 = function(d2, b3) {
      return d2[b3] | d2[b3 + 1] << 8;
    };
    var b4 = function(d2, b3) {
      return (d2[b3] | d2[b3 + 1] << 8 | d2[b3 + 2] << 16 | d2[b3 + 3] << 24) >>> 0;
    };
    var b8 = function(d2, b3) {
      return b4(d2, b3) + b4(d2, b3 + 4) * 4294967296;
    };
    var wbytes = function(d2, b3, v) {
      for (; v; ++b3)
        d2[b3] = v, v >>>= 8;
    };
    var gzh = function(c2, o) {
      var fn = o.filename;
      c2[0] = 31, c2[1] = 139, c2[2] = 8, c2[8] = o.level < 2 ? 4 : o.level == 9 ? 2 : 0, c2[9] = 3;
      if (o.mtime != 0)
        wbytes(c2, 4, Math.floor(new Date(o.mtime || Date.now()) / 1e3));
      if (fn) {
        c2[3] = 8;
        for (var i2 = 0; i2 <= fn.length; ++i2)
          c2[i2 + 10] = fn.charCodeAt(i2);
      }
    };
    var gzs = function(d2) {
      if (d2[0] != 31 || d2[1] != 139 || d2[2] != 8)
        err(6, "invalid gzip data");
      var flg = d2[3];
      var st = 10;
      if (flg & 4)
        st += (d2[10] | d2[11] << 8) + 2;
      for (var zs = (flg >> 3 & 1) + (flg >> 4 & 1); zs > 0; zs -= !d2[st++])
        ;
      return st + (flg & 2);
    };
    var gzl = function(d2) {
      var l = d2.length;
      return (d2[l - 4] | d2[l - 3] << 8 | d2[l - 2] << 16 | d2[l - 1] << 24) >>> 0;
    };
    var gzhl = function(o) {
      return 10 + (o.filename ? o.filename.length + 1 : 0);
    };
    var zlh = function(c2, o) {
      var lv = o.level, fl2 = lv == 0 ? 0 : lv < 6 ? 1 : lv == 9 ? 3 : 2;
      c2[0] = 120, c2[1] = fl2 << 6 | (o.dictionary && 32);
      c2[1] |= 31 - (c2[0] << 8 | c2[1]) % 31;
      if (o.dictionary) {
        var h = adler();
        h.p(o.dictionary);
        wbytes(c2, 2, h.d());
      }
    };
    var zls = function(d2, dict) {
      if ((d2[0] & 15) != 8 || d2[0] >> 4 > 7 || (d2[0] << 8 | d2[1]) % 31)
        err(6, "invalid zlib data");
      if ((d2[1] >> 5 & 1) == +!dict)
        err(6, "invalid zlib data: " + (d2[1] & 32 ? "need" : "unexpected") + " dictionary");
      return (d2[1] >> 3 & 4) + 2;
    };
    function StrmOpt(opts, cb) {
      if (typeof opts == "function")
        cb = opts, opts = {};
      this.ondata = cb;
      return opts;
    }
    var Deflate = /* @__PURE__ */ (function() {
      function Deflate2(opts, cb) {
        if (typeof opts == "function")
          cb = opts, opts = {};
        this.ondata = cb;
        this.o = opts || {};
        this.s = { l: 0, i: 32768, w: 32768, z: 32768 };
        this.b = new u8(98304);
        if (this.o.dictionary) {
          var dict = this.o.dictionary.subarray(-32768);
          this.b.set(dict, 32768 - dict.length);
          this.s.i = 32768 - dict.length;
        }
      }
      Deflate2.prototype.p = function(c2, f3) {
        this.ondata(dopt(c2, this.o, 0, 0, this.s), f3);
      };
      Deflate2.prototype.push = function(chunk, final) {
        if (!this.ondata)
          err(5);
        if (this.s.l)
          err(4);
        var endLen = chunk.length + this.s.z;
        if (endLen > this.b.length) {
          if (endLen > 2 * this.b.length - 32768) {
            var newBuf = new u8(endLen & -32768);
            newBuf.set(this.b.subarray(0, this.s.z));
            this.b = newBuf;
          }
          var split = this.b.length - this.s.z;
          this.b.set(chunk.subarray(0, split), this.s.z);
          this.s.z = this.b.length;
          this.p(this.b, false);
          this.b.set(this.b.subarray(-32768));
          this.b.set(chunk.subarray(split), 32768);
          this.s.z = chunk.length - split + 32768;
          this.s.i = 32766, this.s.w = 32768;
        } else {
          this.b.set(chunk, this.s.z);
          this.s.z += chunk.length;
        }
        this.s.l = final & 1;
        if (this.s.z > this.s.w + 8191 || final) {
          this.p(this.b, final || false);
          this.s.w = this.s.i, this.s.i -= 2;
        }
        if (final) {
          this.s = this.o = {};
          this.b = et;
        }
      };
      Deflate2.prototype.flush = function(sync) {
        if (!this.ondata)
          err(5);
        if (this.s.l)
          err(4);
        this.p(this.b, false);
        this.s.w = this.s.i, this.s.i -= 2;
        if (sync) {
          var c2 = new u8(6);
          c2[0] = this.s.r >> 3;
          var ep = wfblk(c2, this.s.r, et);
          this.s.r = 0;
          this.ondata(c2.subarray(0, ep >> 3), false);
        }
      };
      return Deflate2;
    })();
    exports.Deflate = Deflate;
    var AsyncDeflate = /* @__PURE__ */ (function() {
      function AsyncDeflate2(opts, cb) {
        astrmify([
          bDflt,
          function() {
            return [astrm, Deflate];
          }
        ], this, StrmOpt.call(this, opts, cb), function(ev) {
          var strm = new Deflate(ev.data);
          onmessage = astrm(strm);
        }, 6, 1);
      }
      return AsyncDeflate2;
    })();
    exports.AsyncDeflate = AsyncDeflate;
    function deflate(data, opts, cb) {
      if (!cb)
        cb = opts, opts = {};
      if (typeof cb != "function")
        err(7);
      return cbify(data, opts, [
        bDflt
      ], function(ev) {
        return pbf(deflateSync(ev.data[0], ev.data[1]));
      }, 0, cb);
    }
    function deflateSync(data, opts) {
      return dopt(data, opts || {}, 0, 0);
    }
    var Inflate = /* @__PURE__ */ (function() {
      function Inflate2(opts, cb) {
        if (typeof opts == "function")
          cb = opts, opts = {};
        this.ondata = cb;
        var dict = opts && opts.dictionary && opts.dictionary.subarray(-32768);
        this.s = { i: 0, b: dict ? dict.length : 0 };
        this.o = new u8(32768);
        this.p = new u8(0);
        if (dict)
          this.o.set(dict);
      }
      Inflate2.prototype.e = function(c2) {
        if (!this.ondata)
          err(5);
        if (this.d)
          err(4);
        if (!this.p.length)
          this.p = c2;
        else if (c2.length) {
          var n = new u8(this.p.length + c2.length);
          n.set(this.p), n.set(c2, this.p.length), this.p = n;
        }
      };
      Inflate2.prototype.c = function(final) {
        this.s.i = +(this.d = final || false);
        var bts = this.s.b;
        var dt = inflt(this.p, this.s, this.o);
        this.ondata(slc(dt, bts, this.s.b), this.d);
        this.o = slc(dt, this.s.b - 32768), this.s.b = this.o.length;
        this.p = slc(this.p, this.s.p / 8 | 0), this.s.p &= 7;
      };
      Inflate2.prototype.push = function(chunk, final) {
        this.e(chunk), this.c(final);
      };
      return Inflate2;
    })();
    exports.Inflate = Inflate;
    var AsyncInflate = /* @__PURE__ */ (function() {
      function AsyncInflate2(opts, cb) {
        astrmify([
          bInflt,
          function() {
            return [astrm, Inflate];
          }
        ], this, StrmOpt.call(this, opts, cb), function(ev) {
          var strm = new Inflate(ev.data);
          onmessage = astrm(strm);
        }, 7, 0);
      }
      return AsyncInflate2;
    })();
    exports.AsyncInflate = AsyncInflate;
    function inflate(data, opts, cb) {
      if (!cb)
        cb = opts, opts = {};
      if (typeof cb != "function")
        err(7);
      return cbify(data, opts, [
        bInflt
      ], function(ev) {
        return pbf(inflateSync(ev.data[0], gopt(ev.data[1])));
      }, 1, cb);
    }
    function inflateSync(data, opts) {
      return inflt(data, { i: 2 }, opts && opts.out, opts && opts.dictionary);
    }
    var Gzip = /* @__PURE__ */ (function() {
      function Gzip2(opts, cb) {
        this.c = crc();
        this.l = 0;
        this.v = 1;
        Deflate.call(this, opts, cb);
      }
      Gzip2.prototype.push = function(chunk, final) {
        this.c.p(chunk);
        this.l += chunk.length;
        Deflate.prototype.push.call(this, chunk, final);
      };
      Gzip2.prototype.p = function(c2, f3) {
        var raw = dopt(c2, this.o, this.v && gzhl(this.o), f3 && 8, this.s);
        if (this.v)
          gzh(raw, this.o), this.v = 0;
        if (f3)
          wbytes(raw, raw.length - 8, this.c.d()), wbytes(raw, raw.length - 4, this.l);
        this.ondata(raw, f3);
      };
      Gzip2.prototype.flush = function(sync) {
        Deflate.prototype.flush.call(this, sync);
      };
      return Gzip2;
    })();
    exports.Gzip = Gzip;
    exports.Compress = Gzip;
    var AsyncGzip = /* @__PURE__ */ (function() {
      function AsyncGzip2(opts, cb) {
        astrmify([
          bDflt,
          gze,
          function() {
            return [astrm, Deflate, Gzip];
          }
        ], this, StrmOpt.call(this, opts, cb), function(ev) {
          var strm = new Gzip(ev.data);
          onmessage = astrm(strm);
        }, 8, 1);
      }
      return AsyncGzip2;
    })();
    exports.AsyncGzip = AsyncGzip;
    exports.AsyncCompress = AsyncGzip;
    function gzip(data, opts, cb) {
      if (!cb)
        cb = opts, opts = {};
      if (typeof cb != "function")
        err(7);
      return cbify(data, opts, [
        bDflt,
        gze,
        function() {
          return [gzipSync];
        }
      ], function(ev) {
        return pbf(gzipSync(ev.data[0], ev.data[1]));
      }, 2, cb);
    }
    function gzipSync(data, opts) {
      if (!opts)
        opts = {};
      var c2 = crc(), l = data.length;
      c2.p(data);
      var d2 = dopt(data, opts, gzhl(opts), 8), s2 = d2.length;
      return gzh(d2, opts), wbytes(d2, s2 - 8, c2.d()), wbytes(d2, s2 - 4, l), d2;
    }
    var Gunzip = /* @__PURE__ */ (function() {
      function Gunzip2(opts, cb) {
        this.v = 1;
        this.r = 0;
        Inflate.call(this, opts, cb);
      }
      Gunzip2.prototype.push = function(chunk, final) {
        Inflate.prototype.e.call(this, chunk);
        this.r += chunk.length;
        if (this.v) {
          var p = this.p.subarray(this.v - 1);
          var s2 = p.length > 3 ? gzs(p) : 4;
          if (s2 > p.length) {
            if (!final)
              return;
          } else if (this.v > 1 && this.onmember) {
            this.onmember(this.r - p.length);
          }
          this.p = p.subarray(s2), this.v = 0;
        }
        Inflate.prototype.c.call(this, 0);
        if (this.s.f && !this.s.l) {
          this.v = shft(this.s.p) + 9;
          this.s = { i: 0 };
          this.o = new u8(0);
          this.push(new u8(0), final);
        } else if (final) {
          Inflate.prototype.c.call(this, final);
        }
      };
      return Gunzip2;
    })();
    exports.Gunzip = Gunzip;
    var AsyncGunzip = /* @__PURE__ */ (function() {
      function AsyncGunzip2(opts, cb) {
        var _this = this;
        astrmify([
          bInflt,
          guze,
          function() {
            return [astrm, Inflate, Gunzip];
          }
        ], this, StrmOpt.call(this, opts, cb), function(ev) {
          var strm = new Gunzip(ev.data);
          strm.onmember = function(offset) {
            return postMessage(offset);
          };
          onmessage = astrm(strm);
        }, 9, 0, function(offset) {
          return _this.onmember && _this.onmember(offset);
        });
      }
      return AsyncGunzip2;
    })();
    exports.AsyncGunzip = AsyncGunzip;
    function gunzip(data, opts, cb) {
      if (!cb)
        cb = opts, opts = {};
      if (typeof cb != "function")
        err(7);
      return cbify(data, opts, [
        bInflt,
        guze,
        function() {
          return [gunzipSync];
        }
      ], function(ev) {
        return pbf(gunzipSync(ev.data[0], ev.data[1]));
      }, 3, cb);
    }
    function gunzipSync(data, opts) {
      var st = gzs(data);
      if (st + 8 > data.length)
        err(6, "invalid gzip data");
      return inflt(data.subarray(st, -8), { i: 2 }, opts && opts.out || new u8(gzl(data)), opts && opts.dictionary);
    }
    var Zlib = /* @__PURE__ */ (function() {
      function Zlib2(opts, cb) {
        this.c = adler();
        this.v = 1;
        Deflate.call(this, opts, cb);
      }
      Zlib2.prototype.push = function(chunk, final) {
        this.c.p(chunk);
        Deflate.prototype.push.call(this, chunk, final);
      };
      Zlib2.prototype.p = function(c2, f3) {
        var raw = dopt(c2, this.o, this.v && (this.o.dictionary ? 6 : 2), f3 && 4, this.s);
        if (this.v)
          zlh(raw, this.o), this.v = 0;
        if (f3)
          wbytes(raw, raw.length - 4, this.c.d());
        this.ondata(raw, f3);
      };
      Zlib2.prototype.flush = function(sync) {
        Deflate.prototype.flush.call(this, sync);
      };
      return Zlib2;
    })();
    exports.Zlib = Zlib;
    var AsyncZlib = /* @__PURE__ */ (function() {
      function AsyncZlib2(opts, cb) {
        astrmify([
          bDflt,
          zle,
          function() {
            return [astrm, Deflate, Zlib];
          }
        ], this, StrmOpt.call(this, opts, cb), function(ev) {
          var strm = new Zlib(ev.data);
          onmessage = astrm(strm);
        }, 10, 1);
      }
      return AsyncZlib2;
    })();
    exports.AsyncZlib = AsyncZlib;
    function zlib(data, opts, cb) {
      if (!cb)
        cb = opts, opts = {};
      if (typeof cb != "function")
        err(7);
      return cbify(data, opts, [
        bDflt,
        zle,
        function() {
          return [zlibSync];
        }
      ], function(ev) {
        return pbf(zlibSync(ev.data[0], ev.data[1]));
      }, 4, cb);
    }
    function zlibSync(data, opts) {
      if (!opts)
        opts = {};
      var a2 = adler();
      a2.p(data);
      var d2 = dopt(data, opts, opts.dictionary ? 6 : 2, 4);
      return zlh(d2, opts), wbytes(d2, d2.length - 4, a2.d()), d2;
    }
    var Unzlib = /* @__PURE__ */ (function() {
      function Unzlib2(opts, cb) {
        Inflate.call(this, opts, cb);
        this.v = opts && opts.dictionary ? 2 : 1;
      }
      Unzlib2.prototype.push = function(chunk, final) {
        Inflate.prototype.e.call(this, chunk);
        if (this.v) {
          if (this.p.length < 6 && !final)
            return;
          this.p = this.p.subarray(zls(this.p, this.v - 1)), this.v = 0;
        }
        if (final) {
          if (this.p.length < 4)
            err(6, "invalid zlib data");
          this.p = this.p.subarray(0, -4);
        }
        Inflate.prototype.c.call(this, final);
      };
      return Unzlib2;
    })();
    exports.Unzlib = Unzlib;
    var AsyncUnzlib = /* @__PURE__ */ (function() {
      function AsyncUnzlib2(opts, cb) {
        astrmify([
          bInflt,
          zule,
          function() {
            return [astrm, Inflate, Unzlib];
          }
        ], this, StrmOpt.call(this, opts, cb), function(ev) {
          var strm = new Unzlib(ev.data);
          onmessage = astrm(strm);
        }, 11, 0);
      }
      return AsyncUnzlib2;
    })();
    exports.AsyncUnzlib = AsyncUnzlib;
    function unzlib(data, opts, cb) {
      if (!cb)
        cb = opts, opts = {};
      if (typeof cb != "function")
        err(7);
      return cbify(data, opts, [
        bInflt,
        zule,
        function() {
          return [unzlibSync];
        }
      ], function(ev) {
        return pbf(unzlibSync(ev.data[0], gopt(ev.data[1])));
      }, 5, cb);
    }
    function unzlibSync(data, opts) {
      return inflt(data.subarray(zls(data, opts && opts.dictionary), -4), { i: 2 }, opts && opts.out, opts && opts.dictionary);
    }
    var Decompress = /* @__PURE__ */ (function() {
      function Decompress2(opts, cb) {
        this.o = StrmOpt.call(this, opts, cb) || {};
        this.G = Gunzip;
        this.I = Inflate;
        this.Z = Unzlib;
      }
      Decompress2.prototype.i = function() {
        var _this = this;
        this.s.ondata = function(dat, final) {
          _this.ondata(dat, final);
        };
      };
      Decompress2.prototype.push = function(chunk, final) {
        if (!this.ondata)
          err(5);
        if (!this.s) {
          if (this.p && this.p.length) {
            var n = new u8(this.p.length + chunk.length);
            n.set(this.p), n.set(chunk, this.p.length);
          } else
            this.p = chunk;
          if (this.p.length > 2) {
            this.s = this.p[0] == 31 && this.p[1] == 139 && this.p[2] == 8 ? new this.G(this.o) : (this.p[0] & 15) != 8 || this.p[0] >> 4 > 7 || (this.p[0] << 8 | this.p[1]) % 31 ? new this.I(this.o) : new this.Z(this.o);
            this.i();
            this.s.push(this.p, final);
            this.p = null;
          }
        } else
          this.s.push(chunk, final);
      };
      return Decompress2;
    })();
    exports.Decompress = Decompress;
    var AsyncDecompress = /* @__PURE__ */ (function() {
      function AsyncDecompress2(opts, cb) {
        Decompress.call(this, opts, cb);
        this.queuedSize = 0;
        this.G = AsyncGunzip;
        this.I = AsyncInflate;
        this.Z = AsyncUnzlib;
      }
      AsyncDecompress2.prototype.i = function() {
        var _this = this;
        this.s.ondata = function(err2, dat, final) {
          _this.ondata(err2, dat, final);
        };
        this.s.ondrain = function(size) {
          _this.queuedSize -= size;
          if (_this.ondrain)
            _this.ondrain(size);
        };
      };
      AsyncDecompress2.prototype.push = function(chunk, final) {
        this.queuedSize += chunk.length;
        Decompress.prototype.push.call(this, chunk, final);
      };
      return AsyncDecompress2;
    })();
    exports.AsyncDecompress = AsyncDecompress;
    function decompress(data, opts, cb) {
      if (!cb)
        cb = opts, opts = {};
      if (typeof cb != "function")
        err(7);
      return data[0] == 31 && data[1] == 139 && data[2] == 8 ? gunzip(data, opts, cb) : (data[0] & 15) != 8 || data[0] >> 4 > 7 || (data[0] << 8 | data[1]) % 31 ? inflate(data, opts, cb) : unzlib(data, opts, cb);
    }
    function decompressSync(data, opts) {
      return data[0] == 31 && data[1] == 139 && data[2] == 8 ? gunzipSync(data, opts) : (data[0] & 15) != 8 || data[0] >> 4 > 7 || (data[0] << 8 | data[1]) % 31 ? inflateSync(data, opts) : unzlibSync(data, opts);
    }
    var fltn = function(d2, p, t2, o) {
      for (var k in d2) {
        var val = d2[k], n = p + k, op = o;
        if (Array.isArray(val))
          op = mrg(o, val[1]), val = val[0];
        if (ArrayBuffer.isView(val))
          t2[n] = [val, op];
        else {
          t2[n += "/"] = [new u8(0), op];
          fltn(val, n, t2, o);
        }
      }
    };
    var te = typeof TextEncoder != "undefined" && /* @__PURE__ */ new TextEncoder();
    var td = typeof TextDecoder != "undefined" && /* @__PURE__ */ new TextDecoder();
    var tds = 0;
    try {
      td.decode(et, { stream: true });
      tds = 1;
    } catch (e2) {
    }
    var dutf8 = function(d2) {
      for (var r = "", i2 = 0; ; ) {
        var c2 = d2[i2++];
        var eb = (c2 > 127) + (c2 > 223) + (c2 > 239);
        if (i2 + eb > d2.length)
          return { s: r, r: slc(d2, i2 - 1) };
        if (!eb)
          r += String.fromCharCode(c2);
        else if (eb == 3) {
          c2 = ((c2 & 15) << 18 | (d2[i2++] & 63) << 12 | (d2[i2++] & 63) << 6 | d2[i2++] & 63) - 65536, r += String.fromCharCode(55296 | c2 >> 10, 56320 | c2 & 1023);
        } else if (eb & 1)
          r += String.fromCharCode((c2 & 31) << 6 | d2[i2++] & 63);
        else
          r += String.fromCharCode((c2 & 15) << 12 | (d2[i2++] & 63) << 6 | d2[i2++] & 63);
      }
    };
    var DecodeUTF8 = /* @__PURE__ */ (function() {
      function DecodeUTF82(cb) {
        this.ondata = cb;
        if (tds)
          this.t = new TextDecoder();
        else
          this.p = et;
      }
      DecodeUTF82.prototype.push = function(chunk, final) {
        if (!this.ondata)
          err(5);
        final = !!final;
        if (this.t) {
          this.ondata(this.t.decode(chunk, { stream: true }), final);
          if (final) {
            if (this.t.decode().length)
              err(8);
            this.t = null;
          }
          return;
        }
        if (!this.p)
          err(4);
        var dat = new u8(this.p.length + chunk.length);
        dat.set(this.p);
        dat.set(chunk, this.p.length);
        var _a2 = dutf8(dat), s2 = _a2.s, r = _a2.r;
        if (final) {
          if (r.length)
            err(8);
          this.p = null;
        } else
          this.p = r;
        this.ondata(s2, final);
      };
      return DecodeUTF82;
    })();
    exports.DecodeUTF8 = DecodeUTF8;
    var EncodeUTF8 = /* @__PURE__ */ (function() {
      function EncodeUTF82(cb) {
        this.ondata = cb;
      }
      EncodeUTF82.prototype.push = function(chunk, final) {
        if (!this.ondata)
          err(5);
        if (this.d)
          err(4);
        this.ondata(strToU82(chunk), this.d = final || false);
      };
      return EncodeUTF82;
    })();
    exports.EncodeUTF8 = EncodeUTF8;
    function strToU82(str, latin1) {
      if (latin1) {
        var ar_1 = new u8(str.length);
        for (var i2 = 0; i2 < str.length; ++i2)
          ar_1[i2] = str.charCodeAt(i2);
        return ar_1;
      }
      if (te)
        return te.encode(str);
      var l = str.length;
      var ar = new u8(str.length + (str.length >> 1));
      var ai = 0;
      var w = function(v) {
        ar[ai++] = v;
      };
      for (var i2 = 0; i2 < l; ++i2) {
        if (ai + 5 > ar.length) {
          var n = new u8(ai + 8 + (l - i2 << 1));
          n.set(ar);
          ar = n;
        }
        var c2 = str.charCodeAt(i2);
        if (c2 < 128 || latin1)
          w(c2);
        else if (c2 < 2048)
          w(192 | c2 >> 6), w(128 | c2 & 63);
        else if (c2 > 55295 && c2 < 57344)
          c2 = 65536 + (c2 & 1023 << 10) | str.charCodeAt(++i2) & 1023, w(240 | c2 >> 18), w(128 | c2 >> 12 & 63), w(128 | c2 >> 6 & 63), w(128 | c2 & 63);
        else
          w(224 | c2 >> 12), w(128 | c2 >> 6 & 63), w(128 | c2 & 63);
      }
      return slc(ar, 0, ai);
    }
    function strFromU8(dat, latin1) {
      if (latin1) {
        var r = "";
        for (var i2 = 0; i2 < dat.length; i2 += 16384)
          r += String.fromCharCode.apply(null, dat.subarray(i2, i2 + 16384));
        return r;
      } else if (td) {
        return td.decode(dat);
      } else {
        var _a2 = dutf8(dat), s2 = _a2.s, r = _a2.r;
        if (r.length)
          err(8);
        return s2;
      }
    }
    var dbf = function(l) {
      return l == 1 ? 3 : l < 6 ? 2 : l == 9 ? 1 : 0;
    };
    var slzh = function(d2, b3) {
      return b3 + 30 + b2(d2, b3 + 26) + b2(d2, b3 + 28);
    };
    var zh = function(d2, b3, z) {
      var fnl = b2(d2, b3 + 28), efl = b2(d2, b3 + 30), fn = strFromU8(d2.subarray(b3 + 46, b3 + 46 + fnl), !(b2(d2, b3 + 8) & 2048)), es = b3 + 46 + fnl;
      var _a2 = z64hs(d2, es, efl, z, b4(d2, b3 + 20), b4(d2, b3 + 24), b4(d2, b3 + 42)), sc2 = _a2[0], su = _a2[1], off = _a2[2];
      return [b2(d2, b3 + 10), sc2, su, fn, es + efl + b2(d2, b3 + 32), off];
    };
    var z64hs = function(d2, b3, l, z, sc2, su, off) {
      var nsc = sc2 == 4294967295, nsu = su == 4294967295, noff = off == 4294967295, e2 = b3 + l;
      var nf = nsc + nsu + noff;
      if (z && nf) {
        for (; b3 + 4 < e2; b3 += 4 + b2(d2, b3 + 2)) {
          if (b2(d2, b3) == 1) {
            return [
              nsc ? b8(d2, b3 + 4 + 8 * nsu) : sc2,
              nsu ? b8(d2, b3 + 4) : su,
              noff ? b8(d2, b3 + 4 + 8 * (nsu + nsc)) : off,
              1
            ];
          }
        }
        if (z < 2)
          err(13);
      }
      return [sc2, su, off, 0];
    };
    var exfl = function(ex) {
      var le = 0;
      if (ex) {
        for (var k in ex) {
          var l = ex[k].length;
          if (l > 65535)
            err(9);
          le += l + 4;
        }
      }
      return le;
    };
    var wzh = function(d2, b3, f3, fn, u, c2, ce, co) {
      var fl2 = fn.length, ex = f3.extra, col = co && co.length;
      var exl = exfl(ex);
      wbytes(d2, b3, ce != null ? 33639248 : 67324752), b3 += 4;
      if (ce != null)
        d2[b3++] = 20, d2[b3++] = f3.os;
      d2[b3] = 20, b3 += 2;
      d2[b3++] = f3.flag << 1 | (c2 < 0 && 8), d2[b3++] = u && 8;
      d2[b3++] = f3.compression & 255, d2[b3++] = f3.compression >> 8;
      var dt = new Date(f3.mtime == null ? Date.now() : f3.mtime), y = dt.getFullYear() - 1980;
      if (y < 0 || y > 119)
        err(10);
      wbytes(d2, b3, y << 25 | dt.getMonth() + 1 << 21 | dt.getDate() << 16 | dt.getHours() << 11 | dt.getMinutes() << 5 | dt.getSeconds() >> 1), b3 += 4;
      if (c2 != -1) {
        wbytes(d2, b3, f3.crc);
        wbytes(d2, b3 + 4, c2 < 0 ? -c2 - 2 : c2);
        wbytes(d2, b3 + 8, f3.size);
      }
      wbytes(d2, b3 + 12, fl2);
      wbytes(d2, b3 + 14, exl), b3 += 16;
      if (ce != null) {
        wbytes(d2, b3, col);
        wbytes(d2, b3 + 6, f3.attrs);
        wbytes(d2, b3 + 10, ce), b3 += 14;
      }
      d2.set(fn, b3);
      b3 += fl2;
      if (exl) {
        for (var k in ex) {
          var exf = ex[k], l = exf.length;
          wbytes(d2, b3, +k);
          wbytes(d2, b3 + 2, l);
          d2.set(exf, b3 + 4), b3 += 4 + l;
        }
      }
      if (col)
        d2.set(co, b3), b3 += col;
      return b3;
    };
    var wzf = function(o, b3, c2, d2, e2) {
      wbytes(o, b3, 101010256);
      wbytes(o, b3 + 8, c2);
      wbytes(o, b3 + 10, c2);
      wbytes(o, b3 + 12, d2);
      wbytes(o, b3 + 16, e2);
    };
    var ZipPassThrough = /* @__PURE__ */ (function() {
      function ZipPassThrough2(filename) {
        this.filename = filename;
        this.c = crc();
        this.size = 0;
        this.compression = 0;
      }
      ZipPassThrough2.prototype.process = function(chunk, final) {
        this.ondata(null, chunk, final);
      };
      ZipPassThrough2.prototype.push = function(chunk, final) {
        if (!this.ondata)
          err(5);
        this.c.p(chunk);
        this.size += chunk.length;
        if (final)
          this.crc = this.c.d();
        this.process(chunk, final || false);
      };
      return ZipPassThrough2;
    })();
    exports.ZipPassThrough = ZipPassThrough;
    var ZipDeflate = /* @__PURE__ */ (function() {
      function ZipDeflate2(filename, opts) {
        var _this = this;
        if (!opts)
          opts = {};
        ZipPassThrough.call(this, filename);
        this.d = new Deflate(opts, function(dat, final) {
          _this.ondata(null, dat, final);
        });
        this.compression = 8;
        this.flag = dbf(opts.level);
      }
      ZipDeflate2.prototype.process = function(chunk, final) {
        try {
          this.d.push(chunk, final);
        } catch (e2) {
          this.ondata(e2, null, final);
        }
      };
      ZipDeflate2.prototype.push = function(chunk, final) {
        ZipPassThrough.prototype.push.call(this, chunk, final);
      };
      return ZipDeflate2;
    })();
    exports.ZipDeflate = ZipDeflate;
    var AsyncZipDeflate = /* @__PURE__ */ (function() {
      function AsyncZipDeflate2(filename, opts) {
        var _this = this;
        if (!opts)
          opts = {};
        ZipPassThrough.call(this, filename);
        this.d = new AsyncDeflate(opts, function(err2, dat, final) {
          _this.ondata(err2, dat, final);
        });
        this.compression = 8;
        this.flag = dbf(opts.level);
        this.terminate = this.d.terminate;
      }
      AsyncZipDeflate2.prototype.process = function(chunk, final) {
        this.d.push(chunk, final);
      };
      AsyncZipDeflate2.prototype.push = function(chunk, final) {
        ZipPassThrough.prototype.push.call(this, chunk, final);
      };
      return AsyncZipDeflate2;
    })();
    exports.AsyncZipDeflate = AsyncZipDeflate;
    var Zip = /* @__PURE__ */ (function() {
      function Zip2(cb) {
        this.ondata = cb;
        this.u = [];
        this.d = 1;
      }
      Zip2.prototype.add = function(file) {
        var _this = this;
        if (!this.ondata)
          err(5);
        if (this.d & 2)
          this.ondata(err(4 + (this.d & 1) * 8, 0, 1), null, false);
        else {
          var f3 = strToU82(file.filename), fl_1 = f3.length;
          var com = file.comment, o = com && strToU82(com);
          var u = fl_1 != file.filename.length || o && com.length != o.length;
          var hl_1 = fl_1 + exfl(file.extra) + 30;
          if (fl_1 > 65535)
            this.ondata(err(11, 0, 1), null, false);
          var header = new u8(hl_1);
          wzh(header, 0, file, f3, u, -1);
          var chks_1 = [header];
          var pAll_1 = function() {
            for (var _i = 0, chks_2 = chks_1; _i < chks_2.length; _i++) {
              var chk = chks_2[_i];
              _this.ondata(null, chk, false);
            }
            chks_1 = [];
          };
          var tr_1 = this.d;
          this.d = 0;
          var ind_1 = this.u.length;
          var uf_1 = mrg(file, {
            f: f3,
            u,
            o,
            t: function() {
              if (file.terminate)
                file.terminate();
            },
            r: function() {
              pAll_1();
              if (tr_1) {
                var nxt = _this.u[ind_1 + 1];
                if (nxt)
                  nxt.r();
                else
                  _this.d = 1;
              }
              tr_1 = 1;
            }
          });
          var cl_1 = 0;
          file.ondata = function(err2, dat, final) {
            if (err2) {
              _this.ondata(err2, dat, final);
              _this.terminate();
            } else {
              cl_1 += dat.length;
              chks_1.push(dat);
              if (final) {
                var dd = new u8(16);
                wbytes(dd, 0, 134695760);
                wbytes(dd, 4, file.crc);
                wbytes(dd, 8, cl_1);
                wbytes(dd, 12, file.size);
                chks_1.push(dd);
                uf_1.c = cl_1, uf_1.b = hl_1 + cl_1 + 16, uf_1.crc = file.crc, uf_1.size = file.size;
                if (tr_1)
                  uf_1.r();
                tr_1 = 1;
              } else if (tr_1)
                pAll_1();
            }
          };
          this.u.push(uf_1);
        }
      };
      Zip2.prototype.end = function() {
        var _this = this;
        if (this.d & 2) {
          this.ondata(err(4 + (this.d & 1) * 8, 0, 1), null, true);
          return;
        }
        if (this.d)
          this.e();
        else
          this.u.push({
            r: function() {
              if (!(_this.d & 1))
                return;
              _this.u.splice(-1, 1);
              _this.e();
            },
            t: function() {
            }
          });
        this.d = 3;
      };
      Zip2.prototype.e = function() {
        var bt = 0, l = 0, tl = 0;
        for (var _i = 0, _a2 = this.u; _i < _a2.length; _i++) {
          var f3 = _a2[_i];
          tl += 46 + f3.f.length + exfl(f3.extra) + (f3.o ? f3.o.length : 0);
        }
        var out2 = new u8(tl + 22);
        for (var _b2 = 0, _c = this.u; _b2 < _c.length; _b2++) {
          var f3 = _c[_b2];
          wzh(out2, bt, f3, f3.f, f3.u, -f3.c - 2, l, f3.o);
          bt += 46 + f3.f.length + exfl(f3.extra) + (f3.o ? f3.o.length : 0), l += f3.b;
        }
        wzf(out2, bt, this.u.length, tl, l);
        this.ondata(null, out2, true);
        this.d = 2;
      };
      Zip2.prototype.terminate = function() {
        for (var _i = 0, _a2 = this.u; _i < _a2.length; _i++) {
          var f3 = _a2[_i];
          f3.t();
        }
        this.d = 2;
      };
      return Zip2;
    })();
    exports.Zip = Zip;
    function zip2(data, opts, cb) {
      if (!cb)
        cb = opts, opts = {};
      if (typeof cb != "function")
        err(7);
      var r = {};
      fltn(data, "", r, opts);
      var k = Object.keys(r);
      var lft = k.length, o = 0, tot = 0;
      var slft = lft, files2 = new Array(lft);
      var term = [];
      var tAll = function() {
        for (var i3 = 0; i3 < term.length; ++i3)
          term[i3]();
      };
      var cbd = function(a2, b3) {
        mt(function() {
          cb(a2, b3);
        });
      };
      mt(function() {
        cbd = cb;
      });
      var cbf = function() {
        var out2 = new u8(tot + 22), oe = o, cdl = tot - o;
        tot = 0;
        for (var i3 = 0; i3 < slft; ++i3) {
          var f3 = files2[i3];
          try {
            var l = f3.c.length;
            wzh(out2, tot, f3, f3.f, f3.u, l);
            var badd = 30 + f3.f.length + exfl(f3.extra);
            var loc = tot + badd;
            out2.set(f3.c, loc);
            wzh(out2, o, f3, f3.f, f3.u, l, tot, f3.m), o += 16 + badd + (f3.m ? f3.m.length : 0), tot = loc + l;
          } catch (e2) {
            return cbd(e2, null);
          }
        }
        wzf(out2, o, files2.length, cdl, oe);
        cbd(null, out2);
      };
      if (!lft)
        cbf();
      var _loop_1 = function(i3) {
        var fn = k[i3];
        var _a2 = r[fn], file = _a2[0], p = _a2[1];
        var c2 = crc(), size = file.length;
        c2.p(file);
        var f3 = strToU82(fn), s2 = f3.length;
        var com = p.comment, m = com && strToU82(com), ms = m && m.length;
        var exl = exfl(p.extra);
        var compression = p.level == 0 ? 0 : 8;
        var cbl = function(e2, d2) {
          if (e2) {
            tAll();
            cbd(e2, null);
          } else {
            var l = d2.length;
            files2[i3] = mrg(p, {
              size,
              crc: c2.d(),
              c: d2,
              f: f3,
              m,
              u: s2 != fn.length || m && com.length != ms,
              compression
            });
            o += 30 + s2 + exl + l;
            tot += 76 + 2 * (s2 + exl) + (ms || 0) + l;
            if (!--lft)
              cbf();
          }
        };
        if (s2 > 65535)
          cbl(err(11, 0, 1), null);
        if (!compression)
          cbl(null, file);
        else if (size < 16e4) {
          try {
            cbl(null, deflateSync(file, p));
          } catch (e2) {
            cbl(e2, null);
          }
        } else
          term.push(deflate(file, p, cbl));
      };
      for (var i2 = 0; i2 < slft; ++i2) {
        _loop_1(i2);
      }
      return tAll;
    }
    function zipSync2(data, opts) {
      if (!opts)
        opts = {};
      var r = {};
      var files2 = [];
      fltn(data, "", r, opts);
      var o = 0;
      var tot = 0;
      for (var fn in r) {
        var _a2 = r[fn], file = _a2[0], p = _a2[1];
        var compression = p.level == 0 ? 0 : 8;
        var f3 = strToU82(fn), s2 = f3.length;
        var com = p.comment, m = com && strToU82(com), ms = m && m.length;
        var exl = exfl(p.extra);
        if (s2 > 65535)
          err(11);
        var d2 = compression ? deflateSync(file, p) : file, l = d2.length;
        var c2 = crc();
        c2.p(file);
        files2.push(mrg(p, {
          size: file.length,
          crc: c2.d(),
          c: d2,
          f: f3,
          m,
          u: s2 != fn.length || m && com.length != ms,
          o,
          compression
        }));
        o += 30 + s2 + exl + l;
        tot += 76 + 2 * (s2 + exl) + (ms || 0) + l;
      }
      var out2 = new u8(tot + 22), oe = o, cdl = tot - o;
      for (var i2 = 0; i2 < files2.length; ++i2) {
        var f3 = files2[i2];
        wzh(out2, f3.o, f3, f3.f, f3.u, f3.c.length);
        var badd = 30 + f3.f.length + exfl(f3.extra);
        out2.set(f3.c, f3.o + badd);
        wzh(out2, o, f3, f3.f, f3.u, f3.c.length, f3.o, f3.m), o += 16 + badd + (f3.m ? f3.m.length : 0);
      }
      wzf(out2, o, files2.length, cdl, oe);
      return out2;
    }
    var UnzipPassThrough = /* @__PURE__ */ (function() {
      function UnzipPassThrough2() {
      }
      UnzipPassThrough2.prototype.push = function(chunk, final) {
        this.ondata(null, chunk, final);
      };
      UnzipPassThrough2.compression = 0;
      return UnzipPassThrough2;
    })();
    exports.UnzipPassThrough = UnzipPassThrough;
    var UnzipInflate = /* @__PURE__ */ (function() {
      function UnzipInflate2() {
        var _this = this;
        this.i = new Inflate(function(dat, final) {
          _this.ondata(null, dat, final);
        });
      }
      UnzipInflate2.prototype.push = function(chunk, final) {
        try {
          this.i.push(chunk, final);
        } catch (e2) {
          this.ondata(e2, null, final);
        }
      };
      UnzipInflate2.compression = 8;
      return UnzipInflate2;
    })();
    exports.UnzipInflate = UnzipInflate;
    var AsyncUnzipInflate = /* @__PURE__ */ (function() {
      function AsyncUnzipInflate2(_, sz) {
        var _this = this;
        if (sz < 32e4) {
          this.i = new Inflate(function(dat, final) {
            _this.ondata(null, dat, final);
          });
        } else {
          this.i = new AsyncInflate(function(err2, dat, final) {
            _this.ondata(err2, dat, final);
          });
          this.terminate = this.i.terminate;
        }
      }
      AsyncUnzipInflate2.prototype.push = function(chunk, final) {
        if (this.i.terminate)
          chunk = slc(chunk, 0);
        this.i.push(chunk, final);
      };
      AsyncUnzipInflate2.compression = 8;
      return AsyncUnzipInflate2;
    })();
    exports.AsyncUnzipInflate = AsyncUnzipInflate;
    var Unzip = /* @__PURE__ */ (function() {
      function Unzip2(cb) {
        this.onfile = cb;
        this.k = [];
        this.o = {
          0: UnzipPassThrough
        };
        this.p = et;
      }
      Unzip2.prototype.push = function(chunk, final) {
        var _this = this;
        if (!this.onfile)
          err(5);
        if (!this.p)
          err(4);
        if (this.c > 0) {
          var len2 = Math.min(this.c, chunk.length);
          var toAdd = chunk.subarray(0, len2);
          this.c -= len2;
          if (this.d)
            this.d.push(toAdd, !this.c);
          else
            this.k[0].push(toAdd);
          chunk = chunk.subarray(len2);
          if (chunk.length)
            return this.push(chunk, final);
        } else {
          var f3 = 0, i2 = 0, is = void 0, buf = void 0;
          if (!this.p.length)
            buf = chunk;
          else if (!chunk.length)
            buf = this.p;
          else {
            buf = new u8(this.p.length + chunk.length);
            buf.set(this.p), buf.set(chunk, this.p.length);
          }
          var l = buf.length, oc = this.c, add = oc && this.d;
          var _loop_2 = function() {
            var sig = b4(buf, i2);
            if (sig == 67324752) {
              f3 = 1, is = i2;
              this_1.d = null;
              this_1.c = 0;
              var bf = b2(buf, i2 + 6), cmp_1 = b2(buf, i2 + 8), u = bf & 2048, dd = bf & 8, fnl = b2(buf, i2 + 26), es = b2(buf, i2 + 28);
              if (l > i2 + 30 + fnl + es) {
                var chks_3 = [];
                this_1.k.unshift(chks_3);
                f3 = 2;
                var lsc = b4(buf, i2 + 18), lsu = b4(buf, i2 + 22);
                var fn_1 = strFromU8(buf.subarray(i2 + 30, i2 += 30 + fnl), !u);
                var _a2 = z64hs(buf, i2, es, 2, lsc, lsu, 0), sc_1 = _a2[0], su_1 = _a2[1], z64 = _a2[3];
                if (dd)
                  sc_1 = -1 - z64;
                i2 += es;
                this_1.c = sc_1;
                var d_1;
                var file_1 = {
                  name: fn_1,
                  compression: cmp_1,
                  start: function() {
                    if (!file_1.ondata)
                      err(5);
                    if (!sc_1)
                      file_1.ondata(null, et, true);
                    else {
                      var ctr = _this.o[cmp_1];
                      if (!ctr)
                        file_1.ondata(err(14, "unknown compression type " + cmp_1, 1), null, false);
                      d_1 = sc_1 < 0 ? new ctr(fn_1) : new ctr(fn_1, sc_1, su_1);
                      d_1.ondata = function(err2, dat3, final2) {
                        file_1.ondata(err2, dat3, final2);
                      };
                      for (var _i = 0, chks_4 = chks_3; _i < chks_4.length; _i++) {
                        var dat2 = chks_4[_i];
                        d_1.push(dat2, false);
                      }
                      if (_this.k[0] == chks_3 && _this.c)
                        _this.d = d_1;
                      else
                        d_1.push(et, true);
                    }
                  },
                  terminate: function() {
                    if (d_1 && d_1.terminate)
                      d_1.terminate();
                  }
                };
                if (sc_1 >= 0)
                  file_1.size = sc_1, file_1.originalSize = su_1;
                this_1.onfile(file_1);
              }
              return "break";
            } else if (oc) {
              if (sig == 134695760) {
                is = i2 += 12 + (oc == -2 && 8), f3 = 3, this_1.c = 0;
                return "break";
              } else if (sig == 33639248) {
                is = i2 -= 4, f3 = 3, this_1.c = 0;
                return "break";
              }
            }
          };
          var this_1 = this;
          for (; i2 < l - 4; ++i2) {
            var state_1 = _loop_2();
            if (state_1 === "break")
              break;
          }
          this.p = et;
          if (oc < 0) {
            var dat = f3 ? buf.subarray(0, is - 12 - (oc == -2 && 8) - (b4(buf, is - 16) == 134695760 && 4)) : buf.subarray(0, i2);
            if (add)
              add.push(dat, !!f3);
            else
              this.k[+(f3 == 2)].push(dat);
          }
          if (f3 & 2)
            return this.push(buf.subarray(i2), final);
          this.p = buf.subarray(i2);
        }
        if (final) {
          if (this.c)
            err(13);
          this.p = null;
        }
      };
      Unzip2.prototype.register = function(decoder) {
        this.o[decoder.compression] = decoder;
      };
      return Unzip2;
    })();
    exports.Unzip = Unzip;
    var mt = typeof queueMicrotask == "function" ? queueMicrotask : typeof setTimeout == "function" ? setTimeout : function(fn) {
      fn();
    };
    function unzip(data, opts, cb) {
      if (!cb)
        cb = opts, opts = {};
      if (typeof cb != "function")
        err(7);
      var term = [];
      var tAll = function() {
        for (var i3 = 0; i3 < term.length; ++i3)
          term[i3]();
      };
      var files2 = {};
      var cbd = function(a2, b3) {
        mt(function() {
          cb(a2, b3);
        });
      };
      mt(function() {
        cbd = cb;
      });
      var e2 = data.length - 22;
      for (; b4(data, e2) != 101010256; --e2) {
        if (!e2 || data.length - e2 > 65558) {
          cbd(err(13, 0, 1), null);
          return tAll;
        }
      }
      ;
      var lft = b2(data, e2 + 8);
      if (lft) {
        var c2 = lft;
        var o = b4(data, e2 + 16);
        var z = b4(data, e2 - 20) == 117853008;
        if (z) {
          var ze = b4(data, e2 - 12);
          z = b4(data, ze) == 101075792;
          if (z) {
            c2 = lft = b4(data, ze + 32);
            o = b4(data, ze + 48);
          }
        }
        var fltr = opts && opts.filter;
        var _loop_3 = function(i3) {
          var _a2 = zh(data, o, z), c_1 = _a2[0], sc2 = _a2[1], su = _a2[2], fn = _a2[3], no = _a2[4], off = _a2[5], b3 = slzh(data, off);
          o = no;
          var cbl = function(e3, d2) {
            if (e3) {
              tAll();
              cbd(e3, null);
            } else {
              if (d2)
                files2[fn] = d2;
              if (!--lft)
                cbd(null, files2);
            }
          };
          if (!fltr || fltr({
            name: fn,
            size: sc2,
            originalSize: su,
            compression: c_1
          })) {
            if (!c_1)
              cbl(null, slc(data, b3, b3 + sc2));
            else if (c_1 == 8) {
              var infl = data.subarray(b3, b3 + sc2);
              if (su < 524288 || sc2 > 0.8 * su) {
                try {
                  cbl(null, inflateSync(infl, { out: new u8(su) }));
                } catch (e3) {
                  cbl(e3, null);
                }
              } else
                term.push(inflate(infl, { size: su }, cbl));
            } else
              cbl(err(14, "unknown compression type " + c_1, 1), null);
          } else
            cbl(null, null);
        };
        for (var i2 = 0; i2 < c2; ++i2) {
          _loop_3(i2);
        }
      } else
        cbd(null, {});
      return tAll;
    }
    function unzipSync(data, opts) {
      var files2 = {};
      var e2 = data.length - 22;
      for (; b4(data, e2) != 101010256; --e2) {
        if (!e2 || data.length - e2 > 65558)
          err(13);
      }
      ;
      var c2 = b2(data, e2 + 8);
      if (!c2)
        return {};
      var o = b4(data, e2 + 16);
      var z = b4(data, e2 - 20) == 117853008;
      if (z) {
        var ze = b4(data, e2 - 12);
        z = b4(data, ze) == 101075792;
        if (z) {
          c2 = b4(data, ze + 32);
          o = b4(data, ze + 48);
        }
      }
      var fltr = opts && opts.filter;
      for (var i2 = 0; i2 < c2; ++i2) {
        var _a2 = zh(data, o, z), c_2 = _a2[0], sc2 = _a2[1], su = _a2[2], fn = _a2[3], no = _a2[4], off = _a2[5], b3 = slzh(data, off);
        o = no;
        if (!fltr || fltr({
          name: fn,
          size: sc2,
          originalSize: su,
          compression: c_2
        })) {
          if (!c_2)
            files2[fn] = slc(data, b3, b3 + sc2);
          else if (c_2 == 8)
            files2[fn] = inflateSync(data.subarray(b3, b3 + sc2), { out: new u8(su) });
          else
            err(14, "unknown compression type " + c_2);
        }
      }
      return files2;
    }
  }
});

// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/raster.ts
function label4(mask, w, h) {
  const labels = new Int32Array(w * h), areas = [0], stack = new Int32Array(w * h);
  for (let s2 = 0; s2 < mask.length; s2++) {
    if (!mask[s2] || labels[s2]) continue;
    const id = areas.length;
    let top = 0, area = 0;
    stack[top++] = s2;
    labels[s2] = id;
    while (top) {
      const p = stack[--top], x = p % w;
      area++;
      if (x > 0 && mask[p - 1] && !labels[p - 1]) {
        labels[p - 1] = id;
        stack[top++] = p - 1;
      }
      if (x < w - 1 && mask[p + 1] && !labels[p + 1]) {
        labels[p + 1] = id;
        stack[top++] = p + 1;
      }
      if (p >= w && mask[p - w] && !labels[p - w]) {
        labels[p - w] = id;
        stack[top++] = p - w;
      }
      if (p < w * (h - 1) && mask[p + w] && !labels[p + w]) {
        labels[p + w] = id;
        stack[top++] = p + w;
      }
    }
    areas.push(area);
  }
  return { labels, areas };
}
function nearestFill(labels, w, h) {
  const q = new Int32Array(w * h);
  let head = 0, tail = 0;
  for (let i = 0; i < labels.length; i++) if (labels[i]) q[tail++] = i;
  while (head < tail) {
    const p = q[head++], x = p % w, l = labels[p];
    if (x > 0 && !labels[p - 1]) {
      labels[p - 1] = l;
      q[tail++] = p - 1;
    }
    if (x < w - 1 && !labels[p + 1]) {
      labels[p + 1] = l;
      q[tail++] = p + 1;
    }
    if (p >= w && !labels[p - w]) {
      labels[p - w] = l;
      q[tail++] = p - w;
    }
    if (p < w * (h - 1) && !labels[p + w]) {
      labels[p + w] = l;
      q[tail++] = p + w;
    }
  }
}
function chamfer(feature, w, h) {
  const d2 = new Float32Array(w * h).fill(1e9);
  for (let i = 0; i < d2.length; i++) if (feature[i]) d2[i] = 0;
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      let v = d2[i];
      if (x > 0) v = Math.min(v, d2[i - 1] + 3);
      if (y > 0) {
        v = Math.min(v, d2[i - w] + 3);
        if (x > 0) v = Math.min(v, d2[i - w - 1] + 4);
        if (x < w - 1) v = Math.min(v, d2[i - w + 1] + 4);
      }
      d2[i] = v;
    }
  for (let y = h - 1; y >= 0; y--)
    for (let x = w - 1; x >= 0; x--) {
      const i = y * w + x;
      let v = d2[i];
      if (x < w - 1) v = Math.min(v, d2[i + 1] + 3);
      if (y < h - 1) {
        v = Math.min(v, d2[i + w] + 3);
        if (x < w - 1) v = Math.min(v, d2[i + w + 1] + 4);
        if (x > 0) v = Math.min(v, d2[i + w - 1] + 4);
      }
      d2[i] = v;
    }
  for (let i = 0; i < d2.length; i++) d2[i] /= 3;
  return d2;
}
function thin(mask, w, h) {
  const m = Uint8Array.from(mask);
  const at = (x, y) => x < 0 || y < 0 || x >= w || y >= h ? 0 : m[y * w + x];
  let changed = true;
  const kill = [];
  while (changed) {
    changed = false;
    for (let pass = 0; pass < 2; pass++) {
      kill.length = 0;
      for (let y = 0; y < h; y++)
        for (let x = 0; x < w; x++) {
          if (!m[y * w + x]) continue;
          const p2 = at(x, y - 1), p3 = at(x + 1, y - 1), p4 = at(x + 1, y), p5 = at(x + 1, y + 1), p6 = at(x, y + 1), p7 = at(x - 1, y + 1), p8 = at(x - 1, y), p9 = at(x - 1, y - 1);
          const b2 = p2 + p3 + p4 + p5 + p6 + p7 + p8 + p9;
          if (b2 < 2 || b2 > 6) continue;
          const a2 = (!p2 && p3 ? 1 : 0) + (!p3 && p4 ? 1 : 0) + (!p4 && p5 ? 1 : 0) + (!p5 && p6 ? 1 : 0) + (!p6 && p7 ? 1 : 0) + (!p7 && p8 ? 1 : 0) + (!p8 && p9 ? 1 : 0) + (!p9 && p2 ? 1 : 0);
          if (a2 !== 1) continue;
          if (pass === 0 ? p2 * p4 * p6 === 0 && p4 * p6 * p8 === 0 : p2 * p4 * p8 === 0 && p2 * p6 * p8 === 0)
            kill.push(y * w + x);
        }
      for (const i of kill) m[i] = 0;
      if (kill.length) changed = true;
    }
  }
  return m;
}
function paintLine(mask, w, h, pts, radius, value = 1) {
  const r = Math.max(0.5, radius), r2 = r * r;
  const disc = (cx, cy) => {
    for (let y = Math.max(0, Math.floor(cy - r)); y <= Math.min(h - 1, Math.ceil(cy + r)); y++)
      for (let x = Math.max(0, Math.floor(cx - r)); x <= Math.min(w - 1, Math.ceil(cx + r)); x++)
        if ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r2) mask[y * w + x] = value;
  };
  if (pts.length === 1) disc(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) {
    const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
    const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 0.5));
    for (let k = 0; k <= n; k++) disc(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n);
  }
}

// gen.ts
function rng(seed) {
  let s2 = seed >>> 0;
  return () => {
    s2 = s2 + 1831565813 >>> 0;
    let t2 = s2;
    t2 = Math.imul(t2 ^ t2 >>> 15, t2 | 1);
    t2 ^= t2 + Math.imul(t2 ^ t2 >>> 7, t2 | 61);
    return ((t2 ^ t2 >>> 14) >>> 0) / 4294967296;
  };
}
function drawing(Wmm, Hmm, seed = 1, density = 1) {
  const R = rng(seed), lines = [];
  const area = Wmm * Hmm, nb = Math.max(2, Math.round(area / 1e3 * density)), nf = Math.round(area / 2500 * density);
  let leaves = 0;
  const leaf = (bx, by, ang, L2) => {
    const w = L2 * (0.32 + 0.12 * R()), n = 14, up = [], dn = [], rib = [];
    const c2 = Math.cos(ang), s2 = Math.sin(ang), bend = (R() - 0.5) * 0.25 * L2;
    for (let i = 0; i <= n; i++) {
      const t2 = i / n, off = Math.sin(Math.PI * t2) ** 0.8 * w / 2, bd = Math.sin(Math.PI * t2) * bend;
      const ax = t2 * L2, ay = bd;
      const pt = (o) => [bx + c2 * ax - s2 * (ay + o), by + s2 * ax + c2 * (ay + o)];
      up.push(pt(off));
      dn.push(pt(-off));
      rib.push(pt(0));
    }
    lines.push([...up, ...dn.reverse(), up[0]]);
    if (R() < 0.85) lines.push(R() < 0.7 ? rib : rib.slice(0, Math.round(n * 0.75)));
    leaves++;
  };
  for (let b2 = 0; b2 < nb; b2++) {
    let x = R() * Wmm, y = R() * Hmm, a2 = R() * 2 * Math.PI;
    const len2 = 50 + 40 * R(), br = [[x, y]];
    let da = 0, side = 1, next = 4 + 4 * R();
    for (let d2 = 0; d2 < len2; d2 += 1) {
      da = 0.9 * da + (R() - 0.5) * 0.06;
      a2 += da;
      x += Math.cos(a2);
      y += Math.sin(a2);
      br.push([x, y]);
      if (d2 >= next) {
        leaf(x, y, a2 + side * (0.6 + 0.4 * R()), 9 + 7 * R());
        side = -side;
        next += 6 + 6 * R();
      }
    }
    leaf(x, y, a2, 11 + 5 * R());
    lines.push(br);
  }
  for (let f3 = 0; f3 < nf; f3++) {
    const cx = R() * Wmm, cy = R() * Hmm, r0 = 2 + R(), pr = 5 + 3 * R(), a0 = R() * 6.28;
    const ring = [];
    for (let i = 0; i <= 24; i++) ring.push([cx + r0 * Math.cos(i * Math.PI / 12), cy + r0 * Math.sin(i * Math.PI / 12)]);
    lines.push(ring);
    for (let k = 0; k < 5; k++) {
      const a2 = a0 + k * 2 * Math.PI / 5, p = [];
      for (let i = 0; i <= 20; i++) {
        const t2 = i / 20 * 2 * Math.PI, u = Math.cos(t2) * pr / 2 + pr / 2 + r0 * 0.6, v = Math.sin(t2) * pr * 0.32;
        p.push([cx + Math.cos(a2) * u - Math.sin(a2) * v, cy + Math.sin(a2) * u + Math.cos(a2) * v]);
      }
      lines.push(p);
    }
  }
  return { lines, leaves, branches: nb, flowers: nf };
}
function rasterise(d2, Wmm, Hmm, ppm2, lineMm = 0.3) {
  const w = Math.round(Wmm * ppm2), h = Math.round(Hmm * ppm2), data = new Uint8Array(w * h);
  for (const l of d2.lines) paintLine(data, w, h, l.map(([x, y]) => [x * ppm2, y * ppm2]), Math.max(0.75, lineMm * ppm2 / 2));
  return { data, width: w, height: h, mm_per_px: 1 / ppm2 };
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/arcs.ts
function traceArcs(labels, w, h) {
  const W2 = w + 2, H2 = h + 2;
  const lab = new Int32Array(W2 * H2);
  for (let y = 0; y < h; y++) lab.set(labels.subarray(y * w, y * w + w), (y + 1) * W2 + 1);
  const VW = W2 + 1, nV = VW * (H2 + 1);
  const nbr = new Int32Array(nV * 4).fill(-1), pa = new Int32Array(nV * 4), pb = new Int32Array(nV * 4);
  const deg = new Uint8Array(nV), used = new Uint8Array(nV * 4);
  const link = (u, v, a2, b2) => {
    if (a2 > b2) {
      const t2 = a2;
      a2 = b2;
      b2 = t2;
    }
    for (const [s2, t2] of [[u, v], [v, u]]) {
      const k = s2 * 4 + deg[s2]++;
      nbr[k] = t2;
      pa[k] = a2;
      pb[k] = b2;
    }
  };
  for (let y = 0; y < H2; y++)
    for (let x = 0; x < W2; x++) {
      const l = lab[y * W2 + x];
      if (x + 1 < W2 && lab[y * W2 + x + 1] !== l) link(y * VW + x + 1, (y + 1) * VW + x + 1, l, lab[y * W2 + x + 1]);
      if (y + 1 < H2 && lab[(y + 1) * W2 + x] !== l) link((y + 1) * VW + x, (y + 1) * VW + x + 1, l, lab[(y + 1) * W2 + x]);
    }
  const isNode = (v) => deg[v] !== 2 || pa[v * 4] !== pa[v * 4 + 1] || pb[v * 4] !== pb[v * 4 + 1];
  const mark = (u, v) => {
    for (let k = 0; k < deg[u]; k++) if (nbr[u * 4 + k] === v) used[u * 4 + k] = 1;
    for (let k = 0; k < deg[v]; k++) if (nbr[v * 4 + k] === u) used[v * 4 + k] = 1;
  };
  const xy = (v) => [v % VW - 1, Math.floor(v / VW) - 1];
  const arcs = [];
  const walk = (start, slot, island) => {
    const a2 = pa[slot], b2 = pb[slot];
    const pts = [xy(start)];
    let prev = start, cur = nbr[slot];
    mark(prev, cur);
    pts.push(xy(cur));
    while (!isNode(cur) && cur !== start) {
      const nx = nbr[cur * 4] !== prev ? nbr[cur * 4] : nbr[cur * 4 + 1];
      mark(cur, nx);
      prev = cur;
      cur = nx;
      pts.push(xy(cur));
    }
    arcs.push({ a: a2, b: b2, pts, island });
  };
  for (let v = 0; v < nV; v++)
    if (deg[v] && isNode(v)) {
      for (let k = 0; k < deg[v]; k++) if (!used[v * 4 + k]) walk(v, v * 4 + k, false);
    }
  for (let v = 0; v < nV; v++)
    for (let k = 0; k < deg[v]; k++) if (!used[v * 4 + k]) walk(v, v * 4 + k, true);
  return arcs;
}
var same = (p, q) => p[0] === q[0] && p[1] === q[1];
function simplify(pts, tol) {
  if (pts.length < 3) return pts;
  if (same(pts[0], pts[pts.length - 1])) {
    let far = 0, best = -1;
    pts.forEach((p, i) => {
      const d2 = (p[0] - pts[0][0]) ** 2 + (p[1] - pts[0][1]) ** 2;
      if (d2 > best) {
        best = d2;
        far = i;
      }
    });
    if (far === 0 || far === pts.length - 1) return pts;
    const out2 = [...simplify(pts.slice(0, far + 1), tol).slice(0, -1), ...simplify(pts.slice(far), tol)];
    return out2.length >= 4 ? out2 : pts;
  }
  const keep = new Uint8Array(pts.length);
  keep[0] = keep[pts.length - 1] = 1;
  const stack = [[0, pts.length - 1]];
  while (stack.length) {
    const [i, j] = stack.pop();
    if (j <= i + 1) continue;
    const dx = pts[j][0] - pts[i][0], dy = pts[j][1] - pts[i][1], n = Math.hypot(dx, dy);
    let k = -1, dmax = tol;
    for (let m = i + 1; m < j; m++) {
      const ex = pts[m][0] - pts[i][0], ey = pts[m][1] - pts[i][1];
      const d2 = n > 0 ? Math.abs(ex * dy - ey * dx) / n : Math.hypot(ex, ey);
      if (d2 > dmax) {
        dmax = d2;
        k = m;
      }
    }
    if (k >= 0) {
      keep[k] = 1;
      stack.push([i, k], [k, j]);
    }
  }
  return pts.filter((_, i) => keep[i]);
}
function chaikin(pts, rounds = 2, island = false) {
  const closed = island && pts.length > 3;
  for (let r = 0; r < rounds && pts.length >= 3; r++) {
    const mid2 = [];
    for (let i = 0; i + 1 < pts.length; i++) {
      const [ax, ay] = pts[i], [bx, by] = pts[i + 1];
      mid2.push([0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by], [0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by]);
    }
    pts = closed ? [...mid2, mid2[0]] : [pts[0], ...mid2, pts[pts.length - 1]];
  }
  return pts;
}
var length = (pts) => pts.reduce((t2, p, i) => i ? t2 + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0, 0);

// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/smooth.ts
var STEP = 0.1;
var CORNER_SPAN = 1;
var RADIUS_SCALE = 0.5;
var SIMPLIFY_TOL = 5e-3;
var MAX_RADIUS = 1e3;
var EPS = 1e-9;
function clean(pts, closed) {
  const c2 = [];
  for (const p of pts) {
    if (!Number.isFinite(p[0]) || !Number.isFinite(p[1])) continue;
    const q = c2[c2.length - 1];
    if (!q || Math.hypot(p[0] - q[0], p[1] - q[1]) > EPS) c2.push([p[0], p[1]]);
  }
  if (closed && c2.length > 1) {
    const a2 = c2[0], b2 = c2[c2.length - 1];
    if (Math.hypot(a2[0] - b2[0], a2[1] - b2[1]) > EPS) c2.push([a2[0], a2[1]]);
    else c2[c2.length - 1] = [a2[0], a2[1]];
  }
  return c2;
}
function polyLength(c2) {
  let t2 = 0;
  for (let i = 1; i < c2.length; i++) t2 += Math.hypot(c2[i][0] - c2[i - 1][0], c2[i][1] - c2[i - 1][1]);
  return t2;
}
function resample(c2, closed, h) {
  const m = c2.length;
  const cum = new Float64Array(m);
  for (let i = 1; i < m; i++) cum[i] = cum[i - 1] + Math.hypot(c2[i][0] - c2[i - 1][0], c2[i][1] - c2[i - 1][1]);
  const L2 = cum[m - 1];
  const n = Math.max(closed ? 4 : 2, Math.round(L2 / h));
  const step = L2 / n;
  const N = closed ? n : n + 1;
  const x = new Float64Array(N), y = new Float64Array(N);
  let j = 0;
  for (let i = 0; i < N; i++) {
    if (!closed && i === N - 1) {
      x[i] = c2[m - 1][0];
      y[i] = c2[m - 1][1];
      break;
    }
    const s2 = i * step;
    while (j < m - 2 && cum[j + 1] < s2) j++;
    const sl = cum[j + 1] - cum[j];
    const t2 = sl > 0 ? Math.min(1, Math.max(0, (s2 - cum[j]) / sl)) : 0;
    x[i] = c2[j][0] + t2 * (c2[j + 1][0] - c2[j][0]);
    y[i] = c2[j][1] + t2 * (c2[j + 1][1] - c2[j][1]);
  }
  return { x, y, N, step, L: L2 };
}
function detectCorners(x, y, N, closed, step, cornerDeg) {
  const flagged = new Uint8Array(N);
  const k = Math.max(1, Math.round(CORNER_SPAN / step));
  if (closed ? N <= 2 * k + 1 : N < 2 * Math.ceil(k / 2) + 3) return { peaks: [], flagged };
  const thr = cornerDeg * Math.PI / 180;
  const turn = new Float64Array(N);
  const kmin = Math.ceil(k / 2);
  for (let i = 0; i < N; i++) {
    let a2, b2;
    if (closed) {
      a2 = (i - k + N * 4) % N;
      b2 = (i + k) % N;
    } else {
      const ke = Math.min(k, i, N - 1 - i);
      if (ke < kmin) continue;
      a2 = i - ke;
      b2 = i + ke;
    }
    const ax = x[i] - x[a2], ay = y[i] - y[a2], bx = x[b2] - x[i], by = y[b2] - y[i];
    const la = Math.hypot(ax, ay), lb = Math.hypot(bx, by);
    if (la < EPS || lb < EPS) continue;
    const cs = Math.max(-1, Math.min(1, (ax * bx + ay * by) / (la * lb)));
    turn[i] = Math.acos(cs);
    if (turn[i] > thr) flagged[i] = 1;
  }
  const peaks = [];
  let s0 = 0;
  if (closed) {
    s0 = -1;
    for (let i = 0; i < N; i++) if (!flagged[i]) {
      s0 = i;
      break;
    }
    if (s0 < 0) {
      let bi = 0;
      for (let i = 1; i < N; i++) if (turn[i] > turn[bi]) bi = i;
      return { peaks: [bi], flagged };
    }
  }
  let cluster = [];
  const flush = () => {
    if (!cluster.length) return;
    let mx = -1;
    for (const i of cluster) mx = Math.max(mx, turn[i]);
    const ties = cluster.filter((i) => turn[i] >= mx - 1e-9);
    peaks.push(ties[Math.floor(ties.length / 2)]);
    cluster = [];
  };
  for (let t2 = 0; t2 < N; t2++) {
    const i = closed ? (s0 + t2) % N : t2;
    if (flagged[i]) cluster.push(i);
    else flush();
  }
  flush();
  peaks.sort((a2, b2) => a2 - b2);
  return { peaks, flagged };
}
function radiusAt(px, py, i, k, m, cyc) {
  let a2, b2;
  if (cyc) {
    a2 = ((i - k) % m + m) % m;
    b2 = (i + k) % m;
  } else {
    const ke = Math.min(k, i, m - 1 - i);
    if (ke < 2) return Infinity;
    a2 = i - ke;
    b2 = i + ke;
  }
  const x0 = px[a2], y0 = py[a2], x1 = px[i], y1 = py[i], x2 = px[b2], y2 = py[b2];
  const area2 = Math.abs((x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0));
  if (area2 < 1e-12) return Infinity;
  const r = Math.hypot(x1 - x0, y1 - y0) * Math.hypot(x2 - x1, y2 - y1) * Math.hypot(x2 - x0, y2 - y0) / (2 * area2);
  return Number.isFinite(r) ? r : Infinity;
}
function gaussPiece(px, py, m, cyc, sig) {
  let R = Math.ceil(3 * sig);
  R = cyc ? Math.min(R, Math.floor((m - 1) / 2)) : Math.min(R, m - 1);
  if (R < 1 || !cyc && m < 3) return;
  const w = new Float64Array(R + 1);
  let tot = 0;
  for (let j = 0; j <= R; j++) {
    w[j] = Math.exp(-j * j / (2 * sig * sig));
    tot += j ? 2 * w[j] : w[j];
  }
  for (let j = 0; j <= R; j++) w[j] /= tot;
  const nx = new Float64Array(m), ny = new Float64Array(m);
  const last = m - 1;
  for (let i = 0; i < m; i++) {
    if (!cyc && (i === 0 || i === last)) {
      nx[i] = px[i];
      ny[i] = py[i];
      continue;
    }
    let sx = 0, sy = 0;
    for (let j = -R; j <= R; j++) {
      const idx = i + j;
      let vx, vy;
      if (cyc) {
        const q = (idx % m + m) % m;
        vx = px[q];
        vy = py[q];
      } else if (idx < 0) {
        vx = 2 * px[0] - px[-idx];
        vy = 2 * py[0] - py[-idx];
      } else if (idx > last) {
        const q = 2 * last - idx;
        vx = 2 * px[last] - px[q];
        vy = 2 * py[last] - py[q];
      } else {
        vx = px[idx];
        vy = py[idx];
      }
      const ww = w[Math.abs(j)];
      sx += ww * vx;
      sy += ww * vy;
    }
    nx[i] = sx;
    ny[i] = sy;
  }
  px.set(nx);
  py.set(ny);
}
function relaxPiece(px, py, m, cyc, k, minR) {
  if (m < 5) return;
  for (let pass = 0; pass < 80; pass++) {
    const mask = new Uint8Array(m);
    let any = false;
    for (let i = 0; i < m; i++) {
      if (!cyc && (i === 0 || i === m - 1)) continue;
      if (radiusAt(px, py, i, k, m, cyc) < minR) {
        any = true;
        for (let d2 = -k; d2 <= k; d2++) {
          const q = cyc ? ((i + d2) % m + m) % m : i + d2;
          if (q >= (cyc ? 0 : 1) && q <= (cyc ? m - 1 : m - 2)) mask[q] = 1;
        }
      }
    }
    if (!any) return;
    const nx = Float64Array.from(px), ny = Float64Array.from(py);
    for (let i = 0; i < m; i++) {
      if (!mask[i]) continue;
      let a2 = i - k, b2 = i + k;
      if (cyc) {
        a2 = (a2 % m + m) % m;
        b2 %= m;
      } else {
        a2 = Math.max(0, a2);
        b2 = Math.min(m - 1, b2);
      }
      nx[i] = (px[a2] + 2 * px[i] + px[b2]) / 4;
      ny[i] = (py[a2] + 2 * py[i] + py[b2]) / 4;
    }
    px.set(nx);
    py.set(ny);
  }
}
function smoothPath(pts, closed, opts = {}) {
  const sigma = opts.sigma_mm ?? 0.35;
  const minR = opts.min_radius_mm ?? 0.8;
  const maxShift = opts.max_shift_mm ?? 0.3;
  const cornerDeg = opts.corner_deg ?? 55;
  const unchanged = () => pts.map((p) => [p[0], p[1]]);
  if (pts.length < 3) return unchanged();
  const c2 = clean(pts, closed);
  if (c2.length < (closed ? 4 : 3) || polyLength(c2) < 0.5) return unchanged();
  const m = c2.length;
  const cum = new Float64Array(m);
  for (let i = 1; i < m; i++) cum[i] = cum[i - 1] + Math.hypot(c2[i][0] - c2[i - 1][0], c2[i][1] - c2[i - 1][1]);
  const S = resample(c2, closed, STEP);
  const { N, step } = S;
  const x = S.x, y = S.y;
  const det = detectCorners(x, y, N, closed, step, cornerDeg);
  const corners = det.peaks.filter((i) => closed || i > 0 && i < N - 1);
  for (const i of corners) {
    let bd = Infinity, bv = -1;
    for (let v = 0; v < m; v++) {
      const d2 = Math.hypot(c2[v][0] - x[i], c2[v][1] - y[i]);
      if (d2 < bd) {
        bd = d2;
        bv = v;
      }
    }
    if (bv >= 0 && bd <= step) {
      x[i] = c2[bv][0];
      y[i] = c2[bv][1];
    }
  }
  const ox = Float64Array.from(x), oy = Float64Array.from(y);
  const sig = Math.max(0.01, sigma / step);
  const kr = 3;
  const pieces = [];
  const smoothSub = (start, len2, cyc) => {
    const px = new Float64Array(len2), py = new Float64Array(len2);
    for (let t2 = 0; t2 < len2; t2++) {
      const q = (start + t2) % N;
      px[t2] = x[q];
      py[t2] = y[q];
    }
    if (sigma > 0) gaussPiece(px, py, len2, cyc, sig);
    if (minR > 0) relaxPiece(px, py, len2, cyc, kr, minR);
    const lo = cyc ? 0 : 1, hi = cyc ? len2 : len2 - 1;
    for (let t2 = lo; t2 < hi; t2++) {
      const q = (start + t2) % N;
      ox[q] = px[t2];
      oy[q] = py[t2];
    }
  };
  const wholeRing = closed && corners.length === 0;
  if (wholeRing) smoothSub(0, N, true);
  else if (!closed) {
    const fx = [0, ...corners, N - 1];
    for (let j = 0; j + 1 < fx.length; j++) {
      pieces.push([fx[j], fx[j + 1] - fx[j] + 1, 0]);
      smoothSub(fx[j], fx[j + 1] - fx[j] + 1, false);
    }
  } else {
    for (let j = 0; j < corners.length; j++) {
      const a2 = corners[j], b2 = corners[(j + 1) % corners.length];
      const len2 = ((b2 - a2 + N) % N || N) + 1;
      pieces.push([a2, len2, 0]);
      smoothSub(a2, len2, false);
    }
  }
  const nseg = m - 1;
  const segLen = (j) => cum[j + 1] - cum[j];
  const segDist2 = (px, py, j) => {
    const ax = c2[j][0], ay = c2[j][1], dx = c2[j + 1][0] - ax, dy = c2[j + 1][1] - ay;
    const l2 = dx * dx + dy * dy;
    const t2 = l2 > 0 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
    return Math.hypot(px - (ax + t2 * dx), py - (ay + t2 * dy));
  };
  const devAt = (px, py, s2) => {
    let lo = 0, hi = nseg - 1;
    while (lo < hi) {
      const mid2 = lo + hi + 1 >> 1;
      if (cum[mid2] <= s2) lo = mid2;
      else hi = mid2 - 1;
    }
    const jc = lo, W2 = 1 + maxShift;
    let best = segDist2(px, py, jc);
    let cnt = 1, acc = s2 - cum[jc], j = jc;
    while (cnt < nseg) {
      j--;
      if (j < 0) {
        if (!closed) break;
        j = nseg - 1;
      }
      if (acc > W2) break;
      best = Math.min(best, segDist2(px, py, j));
      acc += segLen(j);
      cnt++;
    }
    acc = cum[jc + 1] - s2;
    j = jc;
    while (cnt < nseg) {
      j++;
      if (j >= nseg) {
        if (!closed) break;
        j = 0;
      }
      if (acc > W2) break;
      best = Math.min(best, segDist2(px, py, j));
      acc += segLen(j);
      cnt++;
    }
    return best;
  };
  const lim = maxShift * 0.999;
  for (let i = 0; i < N; i++) {
    if (ox[i] === x[i] && oy[i] === y[i]) continue;
    const s2 = Math.min(S.L, i * step);
    if (devAt(ox[i], oy[i], s2) <= lim) continue;
    const dx = ox[i] - x[i], dy = oy[i] - y[i];
    let t2 = 1, ok = false;
    for (let it = 0; it < 8; it++) {
      t2 *= 0.6;
      if (devAt(x[i] + t2 * dx, y[i] + t2 * dy, s2) <= lim) {
        ok = true;
        break;
      }
    }
    if (!ok) t2 = 0;
    ox[i] = x[i] + t2 * dx;
    oy[i] = y[i] + t2 * dy;
  }
  const take = (start, len2) => {
    const a2 = [];
    for (let t2 = 0; t2 < len2; t2++) {
      const q = (start + t2) % N;
      a2.push([ox[q], oy[q]]);
    }
    return a2;
  };
  let out2;
  if (wholeRing) {
    out2 = simplify(take(0, N + 1), SIMPLIFY_TOL);
  } else {
    out2 = [];
    pieces.forEach(([start, len2], j) => {
      const sp = simplify(take(start, len2), SIMPLIFY_TOL);
      out2.push(...j ? sp.slice(1) : sp);
    });
    if (closed) {
      const f3 = out2[0];
      out2[out2.length - 1] = [f3[0], f3[1]];
    }
  }
  if (out2.length < (closed ? 4 : 2)) out2 = take(0, closed ? N : N).concat(closed ? [[ox[0], oy[0]]] : []);
  if (!closed) {
    out2[0] = [c2[0][0], c2[0][1]];
    out2[out2.length - 1] = [c2[m - 1][0], c2[m - 1][1]];
  } else {
    out2[0] = [out2[0][0], out2[0][1]];
    out2[out2.length - 1] = [out2[0][0], out2[0][1]];
  }
  return out2;
}
function pathMetrics(pts, closed, opts = {}) {
  const minR = opts.min_radius_mm ?? 0.8;
  const cornerDeg = opts.corner_deg ?? 55;
  const c2 = clean(pts, closed);
  const length_mm = c2.length > 1 ? polyLength(c2) : 0;
  const none = { length_mm, corners: 0, min_radius_mm: MAX_RADIUS, tight_mm: 0 };
  if (pts.length < 3 || c2.length < (closed ? 4 : 3) || length_mm < 0.5) return none;
  const S = resample(c2, closed, STEP / 2);
  const { N, step, x, y } = S;
  const det = detectCorners(x, y, N, closed, step, cornerDeg);
  const peaks = closed ? det.peaks : det.peaks.filter((i) => i > 0 && i < N - 1);
  const kr = Math.max(2, Math.round(RADIUS_SCALE / step));
  const excl = new Uint8Array(N);
  for (let i = 0; i < N; i++) if (det.flagged[i]) excl[i] = 1;
  for (const p of peaks) {
    for (let d2 = -kr; d2 <= kr; d2++) {
      const q = closed ? ((p + d2) % N + N) % N : p + d2;
      if (q >= 0 && q < N) excl[q] = 1;
    }
  }
  const sx = Float64Array.from(x), sy = Float64Array.from(y);
  gaussPiece(sx, sy, N, closed, 0.25 / step);
  const kap = new Float64Array(N);
  for (let i = 0; i < N; i++) {
    let a2, b2;
    if (closed) {
      a2 = ((i - kr) % N + N) % N;
      b2 = (i + kr) % N;
    } else {
      if (i < kr || i > N - 1 - kr) continue;
      a2 = i - kr;
      b2 = i + kr;
    }
    const cr = (sx[i] - sx[a2]) * (sy[b2] - sy[a2]) - (sy[i] - sy[a2]) * (sx[b2] - sx[a2]);
    const d2 = Math.hypot(sx[i] - sx[a2], sy[i] - sy[a2]) * Math.hypot(sx[b2] - sx[i], sy[b2] - sy[i]) * Math.hypot(sx[b2] - sx[a2], sy[b2] - sy[a2]);
    kap[i] = d2 > EPS ? 2 * cr / d2 : 0;
  }
  const w = Math.max(1, Math.round(0.15 / step));
  let minRad = MAX_RADIUS, tight = 0;
  for (let i = 0; i < N; i++) {
    if (excl[i]) continue;
    if (!closed && (i < kr + w || i > N - 1 - kr - w)) continue;
    let sum = 0;
    for (let j = -w; j <= w; j++) sum += kap[closed ? ((i + j) % N + N) % N : i + j];
    const k = Math.abs(sum / (2 * w + 1));
    const r = k > 1 / MAX_RADIUS ? 1 / k : MAX_RADIUS;
    if (r < minRad) minRad = r;
    if (r < minR) tight += step;
  }
  return { length_mm, corners: peaks.length, min_radius_mm: Math.min(minRad, MAX_RADIUS), tight_mm: tight };
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/checks.ts
var TOUCH_TOL = 1e-6;
function cmpId(a2, b2) {
  return a2 < b2 ? -1 : a2 > b2 ? 1 : 0;
}
function buildScene(lines, cellHint) {
  const sorted = lines.slice().sort((p, q) => cmpId(p.id, q.id));
  const pts = sorted.map((l) => {
    const out2 = [];
    for (const p of l.points) {
      if (!p || !Number.isFinite(p[0]) || !Number.isFinite(p[1])) continue;
      const last = out2[out2.length - 1];
      if (last && Math.hypot(p[0] - last[0], p[1] - last[1]) < 1e-9) continue;
      out2.push([p[0], p[1]]);
    }
    return out2;
  });
  let nSeg = 0;
  for (const p of pts) nSeg += Math.max(0, p.length - 1);
  const x0 = new Float64Array(nSeg), y0 = new Float64Array(nSeg);
  const x1 = new Float64Array(nSeg), y1 = new Float64Array(nSeg);
  const len2 = new Float64Array(nSeg), arc0 = new Float64Array(nSeg);
  const line = new Int32Array(nSeg), idx = new Int32Array(nSeg);
  const lineFirst = new Int32Array(sorted.length), lineCount = new Int32Array(sorted.length);
  let minx = Infinity, miny = Infinity, maxx = -Infinity, maxy = -Infinity;
  let s2 = 0;
  for (let li = 0; li < pts.length; li++) {
    const p = pts[li];
    lineFirst[li] = s2;
    lineCount[li] = Math.max(0, p.length - 1);
    let arc = 0;
    for (let k = 0; k + 1 < p.length; k++, s2++) {
      x0[s2] = p[k][0];
      y0[s2] = p[k][1];
      x1[s2] = p[k + 1][0];
      y1[s2] = p[k + 1][1];
      len2[s2] = Math.hypot(x1[s2] - x0[s2], y1[s2] - y0[s2]);
      arc0[s2] = arc;
      arc += len2[s2];
      line[s2] = li;
      idx[s2] = k;
      minx = Math.min(minx, x0[s2], x1[s2]);
      maxx = Math.max(maxx, x0[s2], x1[s2]);
      miny = Math.min(miny, y0[s2], y1[s2]);
      maxy = Math.max(maxy, y0[s2], y1[s2]);
    }
  }
  if (nSeg === 0) {
    minx = miny = 0;
    maxx = maxy = 1;
  }
  const c2 = Math.max(cellHint, (Math.max(maxx - minx, maxy - miny) + 1) / 1e3, 1e-3);
  const gx0 = minx - 1e-9, gy0 = miny - 1e-9;
  const nx = Math.floor((maxx - gx0) / c2) + 1, ny = Math.floor((maxy - gy0) / c2) + 1;
  const grid = { c: c2, gx0, gy0, nx, ny, cells: /* @__PURE__ */ new Map() };
  const eps = 1e-9;
  for (let i = 0; i < nSeg; i++) {
    const sxmin = Math.min(x0[i], x1[i]), sxmax = Math.max(x0[i], x1[i]);
    const cx0 = Math.max(0, Math.floor((sxmin - gx0) / c2)), cx1 = Math.min(nx - 1, Math.floor((sxmax - gx0) / c2));
    const dx = x1[i] - x0[i];
    for (let cx = cx0; cx <= cx1; cx++) {
      const xa = Math.max(sxmin, gx0 + cx * c2), xb = Math.min(sxmax, gx0 + (cx + 1) * c2);
      let ya, yb;
      if (Math.abs(dx) < 1e-12) {
        ya = y0[i];
        yb = y1[i];
      } else {
        const sl = (y1[i] - y0[i]) / dx;
        ya = y0[i] + (xa - x0[i]) * sl;
        yb = y0[i] + (xb - x0[i]) * sl;
      }
      const cy0 = Math.max(0, Math.floor((Math.min(ya, yb) - eps - gy0) / c2));
      const cy1 = Math.min(ny - 1, Math.floor((Math.max(ya, yb) + eps - gy0) / c2));
      for (let cy = cy0; cy <= cy1; cy++) {
        const key2 = cx * ny + cy;
        const arr = grid.cells.get(key2);
        if (arr) arr.push(i);
        else grid.cells.set(key2, [i]);
      }
    }
  }
  return { ids: sorted.map((l) => l.id), nSeg, x0, y0, x1, y1, len: len2, arc0, line, idx, lineFirst, lineCount, pts, grid };
}
function cmpPt(p, q) {
  return p[0] - q[0] || p[1] - q[1];
}
function findCrossings(lines) {
  const sc2 = buildScene(lines, 2);
  const { x0, y0, x1, y1, len: len2, line, idx } = sc2;
  const seen = /* @__PURE__ */ new Set();
  const found = [];
  for (const cell of sc2.grid.cells.values()) {
    for (let i = 0; i < cell.length; i++) {
      const s2 = cell[i];
      for (let j = i + 1; j < cell.length; j++) {
        const u = cell[j];
        if (line[s2] === line[u] && Math.abs(idx[s2] - idx[u]) <= 1) continue;
        if (Math.max(x0[s2], x1[s2]) < Math.min(x0[u], x1[u]) || Math.max(x0[u], x1[u]) < Math.min(x0[s2], x1[s2])) continue;
        if (Math.max(y0[s2], y1[s2]) < Math.min(y0[u], y1[u]) || Math.max(y0[u], y1[u]) < Math.min(y0[s2], y1[s2])) continue;
        const rx = x1[s2] - x0[s2], ry = y1[s2] - y0[s2], sx = x1[u] - x0[u], sy = y1[u] - y0[u];
        const d2 = rx * sy - ry * sx;
        if (Math.abs(d2) <= 1e-12 * len2[s2] * len2[u]) continue;
        const qx = x0[u] - x0[s2], qy = y0[u] - y0[s2];
        const t2 = (qx * sy - qy * sx) / d2, w = (qx * ry - qy * rx) / d2;
        if (!(t2 > 0 && t2 < 1 && w > 0 && w < 1)) continue;
        const px = x0[s2] + t2 * rx, py = y0[s2] + t2 * ry;
        if (Math.hypot(px - x0[s2], py - y0[s2]) < TOUCH_TOL || Math.hypot(px - x1[s2], py - y1[s2]) < TOUCH_TOL || Math.hypot(px - x0[u], py - y0[u]) < TOUCH_TOL || Math.hypot(px - x1[u], py - y1[u]) < TOUCH_TOL) continue;
        const key2 = Math.min(s2, u) * sc2.nSeg + Math.max(s2, u);
        if (seen.has(key2)) continue;
        seen.add(key2);
        found.push({ la: Math.min(line[s2], line[u]), lb: Math.max(line[s2], line[u]), at: [px, py] });
      }
    }
  }
  found.sort((p, q) => p.la - q.la || p.lb - q.lb || cmpPt(p.at, q.at));
  return found.map((f3) => ({ a: sc2.ids[f3.la], b: sc2.ids[f3.lb], at: f3.at }));
}
function findJunctions(sc2) {
  const out2 = /* @__PURE__ */ new Map();
  const nL = sc2.ids.length;
  const { grid, x0, y0, x1, y1, len: len2, line, idx } = sc2;
  for (let li = 0; li < nL; li++) {
    const p = sc2.pts[li];
    if (p.length < 2) continue;
    for (const first of [true, false]) {
      const e2 = first ? p[0] : p[p.length - 1];
      const cx0 = Math.max(0, Math.floor((e2[0] - TOUCH_TOL - grid.gx0) / grid.c));
      const cx1 = Math.min(grid.nx - 1, Math.floor((e2[0] + TOUCH_TOL - grid.gx0) / grid.c));
      const cy0 = Math.max(0, Math.floor((e2[1] - TOUCH_TOL - grid.gy0) / grid.c));
      const cy1 = Math.min(grid.ny - 1, Math.floor((e2[1] + TOUCH_TOL - grid.gy0) / grid.c));
      for (let cx = cx0; cx <= cx1; cx++) for (let cy = cy0; cy <= cy1; cy++) {
        const cell = grid.cells.get(cx * grid.ny + cy);
        if (!cell) continue;
        for (const s2 of cell) {
          const m = line[s2];
          if (m === li && idx[s2] === (first ? 0 : sc2.lineCount[li] - 1)) continue;
          const dx = x1[s2] - x0[s2], dy = y1[s2] - y0[s2];
          const t2 = Math.min(1, Math.max(0, ((e2[0] - x0[s2]) * dx + (e2[1] - y0[s2]) * dy) / (len2[s2] * len2[s2])));
          if (Math.hypot(e2[0] - (x0[s2] + t2 * dx), e2[1] - (y0[s2] + t2 * dy)) >= TOUCH_TOL) continue;
          const key2 = Math.min(li, m) * nL + Math.max(li, m);
          const arr = out2.get(key2);
          if (!arr) out2.set(key2, [[e2[0], e2[1]]]);
          else if (!arr.some((q) => Math.hypot(q[0] - e2[0], q[1] - e2[1]) < 1e-9)) arr.push([e2[0], e2[1]]);
        }
      }
    }
  }
  return out2;
}
function findPinches(lines, min_gap_mm, ignore_mm) {
  const g = min_gap_mm;
  if (!(g > 0) || !Number.isFinite(g)) return [];
  const ignore = ignore_mm === void 0 ? 1.5 * g : ignore_mm;
  const sc2 = buildScene(lines, Math.max(2 * g, 0.5));
  if (sc2.nSeg === 0) return [];
  const { grid, x0, y0, x1, y1, len: len2, arc0, line } = sc2;
  const nL = sc2.ids.length;
  const junc = findJunctions(sc2);
  const g22 = g * g, bend = 4 * g;
  const step = Math.min(Math.max(g / 4, 0.02), 0.25);
  const seen = new Int32Array(sc2.nSeg);
  let stamp = 0, counter = 0;
  const out2 = [];
  const hb = [], hd = [], hx = [], hy = [];
  for (let la = 0; la < nL; la++) {
    const active = /* @__PURE__ */ new Map();
    const fin = (r) => {
      out2.push({ la, lb: r.b, s: r.start, p: { a: sc2.ids[la], b: sc2.ids[r.b], at: r.at, gap_mm: Math.sqrt(r.d2), length_mm: r.end - r.start } });
    };
    const first = sc2.lineFirst[la], cnt = sc2.lineCount[la];
    for (let k = 0; k < cnt; k++) {
      const sg = first + k;
      const n = Math.max(1, Math.ceil(len2[sg] / step));
      const last = k === cnt - 1 ? n : n - 1;
      for (let m = 0; m <= last; m++) {
        const f3 = m / n;
        const px = x0[sg] + f3 * (x1[sg] - x0[sg]), py = y0[sg] + f3 * (y1[sg] - y0[sg]);
        const arc = arc0[sg] + f3 * len2[sg];
        counter++;
        stamp++;
        hb.length = 0;
        hd.length = 0;
        hx.length = 0;
        hy.length = 0;
        const cx0 = Math.max(0, Math.floor((px - g - grid.gx0) / grid.c));
        const cx1 = Math.min(grid.nx - 1, Math.floor((px + g - grid.gx0) / grid.c));
        const cy0 = Math.max(0, Math.floor((py - g - grid.gy0) / grid.c));
        const cy1 = Math.min(grid.ny - 1, Math.floor((py + g - grid.gy0) / grid.c));
        for (let cx = cx0; cx <= cx1; cx++) for (let cy = cy0; cy <= cy1; cy++) {
          const cell = grid.cells.get(cx * grid.ny + cy);
          if (!cell) continue;
          for (let ci = 0; ci < cell.length; ci++) {
            const s2 = cell[ci];
            if (seen[s2] === stamp) continue;
            seen[s2] = stamp;
            const lb = line[s2];
            if (lb < la) continue;
            if (lb === la && arc0[s2] + len2[s2] < arc + bend) continue;
            const dx = x1[s2] - x0[s2], dy = y1[s2] - y0[s2];
            const t2 = Math.min(1, Math.max(0, ((px - x0[s2]) * dx + (py - y0[s2]) * dy) / (len2[s2] * len2[s2])));
            const qx = x0[s2] + t2 * dx, qy = y0[s2] + t2 * dy;
            const d2 = (px - qx) * (px - qx) + (py - qy) * (py - qy);
            if (d2 >= g22) continue;
            if (lb === la && arc0[s2] + t2 * len2[s2] - arc < bend) continue;
            const J = junc.get(la * nL + lb);
            if (J && J.some((q) => Math.hypot(px - q[0], py - q[1]) < ignore)) continue;
            const h = hb.indexOf(lb);
            if (h < 0) {
              hb.push(lb);
              hd.push(d2);
              hx.push(qx);
              hy.push(qy);
            } else if (d2 < hd[h]) {
              hd[h] = d2;
              hx[h] = qx;
              hy[h] = qy;
            }
          }
        }
        for (let h = 0; h < hb.length; h++) {
          const r = active.get(hb[h]);
          const at = [(px + hx[h]) / 2, (py + hy[h]) / 2];
          if (!r) active.set(hb[h], { b: hb[h], start: arc, end: arc, last: counter, d2: hd[h], at });
          else {
            r.end = arc;
            r.last = counter;
            if (hd[h] < r.d2) {
              r.d2 = hd[h];
              r.at = at;
            }
          }
        }
        for (const [b2, r] of active) if (r.last !== counter) {
          fin(r);
          active.delete(b2);
        }
      }
    }
    for (const r of active.values()) fin(r);
  }
  out2.sort((p, q) => p.la - q.la || p.lb - q.lb || p.s - q.s);
  return out2.map((o) => o.p);
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/engine/outline.ts
var DEFAULT_CELL_MM2 = 0.4;
var STAND_SAGITTA_MM = 0.5;
function sagitta(p) {
  const [ax, ay] = p[0], [bx, by] = p[p.length - 1], dx = bx - ax, dy = by - ay, n = Math.hypot(dx, dy);
  let m = 0;
  for (const [x, y] of p) m = Math.max(m, n > 0 ? Math.abs((x - ax) * dy - (y - ay) * dx) / n : Math.hypot(x - ax, y - ay));
  return m;
}
function strokeWidth(ink2) {
  const { data, width: w, height: h } = ink2;
  const inv = new Uint8Array(data.length);
  for (let i = 0; i < inv.length; i++) inv[i] = data[i] ? 0 : 1;
  const d2 = chamfer(inv, w, h), v = [];
  for (let i = 0; i < data.length; i++) if (data[i]) v.push(d2[i]);
  if (!v.length) return 2;
  v.sort((a2, b2) => a2 - b2);
  return Math.max(2, 2 * v[v.length >> 1]);
}
var STYLE_SMOOTH = { sigma_mm: 0.9, min_radius_mm: 1.6, max_shift_mm: 0.8, corner_deg: 100 };
function interpretOutline(ink2, opts = {}) {
  const { width: w, height: h, mm_per_px: mm } = ink2;
  const tol = (opts.simplify_mm ?? 0.12) / mm;
  const sw = strokeWidth(ink2), solid = new Uint8Array(w * h);
  const white = new Uint8Array(w * h);
  for (let i = 0; i < white.length; i++) white[i] = ink2.data[i] ? 0 : 1;
  const depth = chamfer(white, w, h), core = new Uint8Array(w * h);
  let anyCore = false;
  for (let i = 0; i < core.length; i++) if (depth[i] > 2 * sw) {
    core[i] = 1;
    anyCore = true;
  }
  let data = ink2.data;
  if (anyCore) {
    const toCore = chamfer(core, w, h);
    data = Uint8Array.from(ink2.data);
    for (let i = 0; i < data.length; i++) if (data[i] && toCore[i] <= 1.5 * sw) {
      data[i] = 0;
      white[i] = 1;
      solid[i] = 1;
    }
  }
  const cc = label4(white, w, h);
  const minPx = 0.2 / (mm * mm), remap = new Int32Array(cc.areas.length);
  let n = 0;
  for (let i = 1; i < cc.areas.length; i++) if (cc.areas[i] >= minPx) remap[i] = ++n;
  if (!n) throw new Error("no enclosed areas found in the drawing");
  const labels = cc.labels;
  for (let i = 0; i < labels.length; i++) labels[i] = remap[labels[i]];
  nearestFill(labels, w, h);
  const area = new Float64Array(n + 1), sx = new Float64Array(n + 1), sy = new Float64Array(n + 1);
  const dark = new Float64Array(n + 1);
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) {
    const l = labels[i];
    area[l]++;
    sx[l] += x;
    sy[l] += y;
    dark[l] += solid[i];
  }
  const cells = [];
  for (let id = 1; id <= n; id++)
    cells.push({ id, color: dark[id] > area[id] / 2 ? "#2b2b2b" : tint(id), area_mm2: area[id] * mm * mm, centroid: [sx[id] / area[id] * mm, sy[id] / area[id] * mm] });
  const arcs = traceArcs(labels, w, h);
  const walls = [], rough = [];
  const wallPx = new Uint8Array(w * h);
  const border = Array.from({ length: n + 1 }, () => /* @__PURE__ */ new Map());
  for (const arc of arcs) {
    for (const [x, y] of arc.pts) wallPx[Math.min(h - 1, y) * w + Math.min(w - 1, x)] = 1;
    if (arc.a === 0) continue;
    const len2 = length(arc.pts);
    border[arc.a].set(arc.b, (border[arc.a].get(arc.b) ?? 0) + len2);
    border[arc.b].set(arc.a, (border[arc.b].get(arc.a) ?? 0) + len2);
    const style = opts.styled && !(arc.island && length(arc.pts) * mm < 20) ? STYLE_SMOOTH : void 0;
    const p = smoothPath(arc.pts.map(([x, y]) => [x * mm, y * mm]), arc.island, style);
    walls.push({ id: `w${walls.length + 1}`, a: arc.a, b: arc.b, level: 0, closed: arc.island, free: false, length_mm: length(p), points: p });
    rough.push(arc);
  }
  for (let pass = 0; pass < 3; pass++) {
    const bad = new Set(findCrossings(walls).flatMap((c2) => [c2.a, c2.b]));
    if (!bad.size) break;
    walls.forEach((wl, i) => {
      if (!bad.has(wl.id)) return;
      wl.points = pass === 0 && opts.styled ? smoothPath(rough[i].pts.map(([x, y]) => [x * mm, y * mm]), rough[i].island) : chaikin(simplify(rough[i].pts, tol), 2, rough[i].island).map(([x, y]) => [x * mm, y * mm]);
      wl.length_mm = length(wl.points);
    });
  }
  const dist = chamfer(wallPx, w, h), width = new Float64Array(n + 1);
  for (let i = 0; i < dist.length; i++) if (dist[i] > width[labels[i]]) width[labels[i]] = dist[i];
  for (let id = 1; id <= n; id++) width[id] *= 2 * mm;
  assignLevels(walls, sizeTree(n, area, width, border, mm), n);
  const default_level = Math.sqrt(DEFAULT_CELL_MM2);
  const r = Math.round(sw * 1.5) + 1;
  const loose = new Uint8Array(w * h);
  for (let i = 0; i < loose.length; i++) loose[i] = data[i] && dist[i] > r ? 1 : 0;
  for (const path of strokes(thin(loose, w, h), w, h)) {
    const p = smoothPath(path.map(([x, y]) => [x * mm, y * mm]), false, opts.styled ? STYLE_SMOOTH : void 0);
    const reach = (r + 4) * mm;
    for (const end of [0, p.length - 1]) {
      let best = null, bd = reach;
      for (const wl of walls) {
        if (wl.free) continue;
        for (let i = 1; i < wl.points.length; i++) {
          const [ax, ay] = wl.points[i - 1], [bx, by] = wl.points[i], dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
          const t2 = l2 ? Math.max(0, Math.min(1, ((p[end][0] - ax) * dx + (p[end][1] - ay) * dy) / l2)) : 0;
          const q = [ax + t2 * dx, ay + t2 * dy], d2 = Math.hypot(p[end][0] - q[0], p[end][1] - q[1]);
          if (d2 < bd) {
            bd = d2;
            best = q;
          }
        }
      }
      if (best) {
        if (end === 0) p.unshift(best);
        else p.push(best);
      }
    }
    const len2 = length(p);
    if (len2 < 1) continue;
    const [mx, my] = path[path.length >> 1];
    const cell = labels[Math.min(h - 1, Math.floor(my)) * w + Math.min(w - 1, Math.floor(mx))];
    const stands = sagitta(p) >= STAND_SAGITTA_MM && len2 >= 4;
    const level = stands ? len2 / 3 : Math.min(len2 / 3, default_level * 0.99);
    walls.push({ id: `w${walls.length + 1}`, a: cell, b: cell, level, closed: false, free: true, length_mm: len2, points: p });
  }
  return {
    schema: "design-graph/0.3",
    kind: "outline",
    window_mm: [w * mm, h * mm],
    cells,
    walls,
    default_level,
    max_level: Math.max(default_level, ...walls.map((x) => x.level)),
    label_map: { width: w, height: h, mm_per_px: mm, labels },
    stroke_px: sw,
    warnings: []
  };
}
function tint(id) {
  const hue = id * 0.618034 % 1 * 360;
  return `hsl(${hue.toFixed(0)} 55% 86%)`;
}
function sizeTree(n, areaPx, widthMm, border, mm) {
  const K = Math.sqrt(Math.PI) / 2;
  const area = /* @__PURE__ */ new Map(), wid = /* @__PURE__ */ new Map(), nb = /* @__PURE__ */ new Map();
  for (let i = 1; i <= n; i++) {
    area.set(i, areaPx[i] * mm * mm);
    wid.set(i, widthMm[i]);
    nb.set(i, new Map(border[i]));
  }
  const size = (i) => Math.min(Math.sqrt(area.get(i)), K * wid.get(i));
  const merges = [];
  let next = n + 1, level = 0;
  while (area.size > 1) {
    let s2 = -1;
    for (const i of area.keys()) if (nb.get(i).size && (s2 < 0 || size(i) < size(s2))) s2 = i;
    if (s2 < 0) break;
    let t2 = -1, best = -1;
    for (const [m, len2] of nb.get(s2)) if (len2 > best) {
      best = len2;
      t2 = m;
    }
    level = Math.max(level, size(s2));
    const id = next++, joined = /* @__PURE__ */ new Map();
    for (const k of [s2, t2]) {
      for (const [m, len2] of nb.get(k)) if (m !== s2 && m !== t2) {
        joined.set(m, (joined.get(m) ?? 0) + len2);
        nb.get(m).delete(k);
      }
      nb.delete(k);
    }
    area.set(id, area.get(s2) + area.get(t2));
    wid.set(id, Math.max(wid.get(s2), wid.get(t2)));
    area.delete(s2);
    area.delete(t2);
    wid.delete(s2);
    wid.delete(t2);
    nb.set(id, joined);
    for (const [m, len2] of joined) nb.get(m).set(id, len2);
    merges.push([s2, t2, id, level]);
  }
  return merges;
}
function assignLevels(walls, merges, n) {
  const rep = Array.from({ length: n + 1 }, (_, i) => i), leaf = /* @__PURE__ */ new Map();
  const find = (i) => {
    while (rep[i] !== i) i = rep[i] = rep[rep[i]];
    return i;
  };
  let pending = walls;
  for (const [a2, b2, id, level] of merges) {
    const la = leaf.get(a2) ?? a2, lb = leaf.get(b2) ?? b2;
    leaf.set(id, la);
    rep[find(lb)] = find(la);
    pending = pending.filter((wl) => find(wl.a) === find(wl.b) ? (wl.level = level, false) : true);
  }
  const top = merges.length ? merges[merges.length - 1][3] : 0;
  for (const wl of pending) wl.level = top + 1;
}
function strokes(skel, w, h) {
  const todo = /* @__PURE__ */ new Set();
  for (let i = 0; i < skel.length; i++) if (skel[i]) todo.add(i);
  const nbrs = (p) => {
    const x = p % w, y = (p - x) / w, out3 = [];
    for (let dy = -1; dy <= 1; dy++)
      for (let dx = -1; dx <= 1; dx++) {
        if (!dx && !dy) continue;
        const X = x + dx, Y = y + dy;
        if (X >= 0 && Y >= 0 && X < w && Y < h && todo.has(Y * w + X)) out3.push(Y * w + X);
      }
    return out3;
  };
  const out2 = [];
  while (todo.size) {
    let start = -1;
    for (const p of todo) {
      if (start < 0) start = p;
      if (nbrs(p).length === 1) {
        start = p;
        break;
      }
    }
    const path = [start];
    todo.delete(start);
    for (; ; ) {
      const cur = path[path.length - 1], nb = nbrs(cur);
      if (!nb.length) break;
      const nx = nb.find((p) => Math.abs(p % w - cur % w) + Math.abs(Math.floor(p / w) - Math.floor(cur / w)) === 1) ?? nb[0];
      path.push(nx);
      todo.delete(nx);
    }
    if (path.length >= 4) out2.push(path.map((p) => [p % w + 0.5, Math.floor(p / w) + 0.5]));
  }
  return out2;
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/graph.ts
function distToWall(w, p) {
  let best = Infinity;
  for (let i = 1; i < w.points.length; i++) {
    const [ax, ay] = w.points[i - 1], [bx, by] = w.points[i];
    const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
    const t2 = l2 ? Math.max(0, Math.min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / l2)) : 0;
    best = Math.min(best, Math.hypot(p[0] - ax - t2 * dx, p[1] - ay - t2 * dy));
  }
  return best;
}
function midpoint(pts) {
  let total = 0;
  for (let i = 1; i < pts.length; i++) total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  let run = 0;
  for (let i = 1; i < pts.length; i++) {
    const seg = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    if (run + seg >= total / 2 && seg > 0) {
      const t2 = (total / 2 - run) / seg;
      return [pts[i - 1][0] + t2 * (pts[i][0] - pts[i - 1][0]), pts[i - 1][1] + t2 * (pts[i][1] - pts[i - 1][1])];
    }
    run += seg;
  }
  return pts[0];
}
function wallAt(design2, p, reach = 1.5) {
  let best, d2 = reach;
  for (const w of design2.walls) {
    const k = distToWall(w, p);
    if (k < d2) {
      d2 = k;
      best = w;
    }
  }
  return best;
}
function cellAt(design2, p) {
  const m = design2.label_map, x = Math.floor(p[0] / m.mm_per_px), y = Math.floor(p[1] / m.mm_per_px);
  return x < 0 || y < 0 || x >= m.width || y >= m.height ? 0 : m.labels[y * m.width + x];
}
function replay(design2, ops) {
  const s2 = { level: design2.default_level, overrides: /* @__PURE__ */ new Map(), colors: /* @__PURE__ */ new Map(), unresolved: 0 };
  for (const o of ops) {
    if (o.op === "set_level") s2.level = o.level;
    else if (o.op === "set_wall" || o.op === "reset_wall") {
      const w = wallAt(design2, o.at);
      if (!w) s2.unresolved++;
      else if (o.op === "set_wall") s2.overrides.set(w.id, o.wire);
      else s2.overrides.delete(w.id);
    } else if (o.op === "merge") {
      const g = cellGroups(design2, s2), ga = g.get(cellAt(design2, o.a)), gb = g.get(cellAt(design2, o.b));
      let hit = 0;
      if (ga !== void 0 && gb !== void 0 && ga !== gb)
        for (const w of design2.walls) {
          const x = g.get(w.a), y = g.get(w.b);
          if (x === ga && y === gb || x === gb && y === ga) {
            s2.overrides.set(w.id, false);
            hit++;
          }
        }
      if (!hit) s2.unresolved++;
    } else if (o.op === "set_color") {
      const c2 = cellAt(design2, o.at);
      if (!c2) {
        s2.unresolved++;
        continue;
      }
      const g = cellGroups(design2, s2), gc = g.get(c2);
      for (const cell of design2.cells) if (g.get(cell.id) === gc) s2.colors.set(cell.id, o.color);
    }
  }
  return s2;
}
function isWire(w, s2) {
  return s2.overrides.get(w.id) ?? w.level > s2.level;
}
function cellGroups(design2, s2) {
  const rep = new Map(design2.cells.map((c2) => [c2.id, c2.id]));
  const find = (i) => {
    let r = i;
    while (rep.get(r) !== r) r = rep.get(r);
    while (rep.get(i) !== r) {
      const n = rep.get(i);
      rep.set(i, r);
      i = n;
    }
    return r;
  };
  for (const w of design2.walls) if (!w.free && !isWire(w, s2)) rep.set(find(w.b), find(w.a));
  return new Map(design2.cells.map((c2) => [c2.id, find(c2.id)]));
}
function groupInfo(design2, groups, s2) {
  const out2 = /* @__PURE__ */ new Map(), lead = /* @__PURE__ */ new Map();
  for (const c2 of design2.cells) {
    const g = groups.get(c2.id), painted = s2.colors.has(c2.id);
    const info = out2.get(g) ?? { id: g, area_mm2: 0, color: c2.color, painted: false, at: c2.centroid };
    info.area_mm2 += c2.area_mm2;
    const rank = c2.area_mm2 + (painted ? 1e9 : 0);
    if (rank > (lead.get(g) ?? -1)) {
      lead.set(g, rank);
      info.color = s2.colors.get(c2.id) ?? c2.color;
      info.painted = painted;
      info.at = c2.centroid;
    }
    out2.set(g, info);
  }
  return out2;
}
function chainWires(design2, s2) {
  const walls = design2.walls.filter((w) => isWire(w, s2));
  const rep = new Map(walls.map((w) => [w.id, w.id]));
  const find = (i) => {
    while (rep.get(i) !== i) i = rep.get(i);
    return i;
  };
  const ends = /* @__PURE__ */ new Map();
  const heading = (pts, from, step) => {
    const p0 = pts[from];
    let i = from + step;
    while (i + step >= 0 && i + step < pts.length && Math.hypot(pts[i][0] - p0[0], pts[i][1] - p0[1]) < 1) i += step;
    const d2 = Math.hypot(pts[i][0] - p0[0], pts[i][1] - p0[1]) || 1;
    return [(pts[i][0] - p0[0]) / d2, (pts[i][1] - p0[1]) / d2];
  };
  for (const w of walls) {
    if (w.closed || w.free || w.points.length < 2) continue;
    const n = w.points.length - 1;
    for (const [at, step] of [[0, 1], [n, -1]]) {
      const k = w.points[at][0].toFixed(3) + "," + w.points[at][1].toFixed(3);
      ends.set(k, [...ends.get(k) ?? [], { wall: w.id, dir: heading(w.points, at, step) }]);
    }
  }
  for (const list of ends.values()) {
    const pairs = [];
    for (let i = 0; i < list.length; i++)
      for (let j = i + 1; j < list.length; j++)
        pairs.push([list[i].dir[0] * list[j].dir[0] + list[i].dir[1] * list[j].dir[1], i, j]);
    pairs.sort((x, y) => x[0] - y[0]);
    const taken = /* @__PURE__ */ new Set();
    for (const [dot, i, j] of pairs) {
      if (taken.has(i) || taken.has(j)) continue;
      if (list.length > 2 && dot > -0.5) break;
      taken.add(i);
      taken.add(j);
      if (find(list[i].wall) !== find(list[j].wall)) rep.set(find(list[j].wall), find(list[i].wall));
    }
  }
  const out2 = /* @__PURE__ */ new Map();
  for (const w of walls) {
    const r = find(w.id);
    const wire = out2.get(r) ?? { walls: [], length_mm: 0 };
    wire.walls.push(w.id);
    wire.length_mm += w.length_mm;
    out2.set(r, wire);
  }
  return [...out2.values()];
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/card.ts
var CARD = {
  w: 63.5,
  h: 88.9,
  r: 3.175,
  // 2.5 x 3.5 in blank, measured
  wire: 0.28,
  // wire thickness, measured
  middle_inset: 3.861,
  // card edge to middle-frame centre-line, measured on the prototype
  window: { x: 8.25, y: 8, w: 47, h: 36 }
};

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/scad.ts
var SCAD_DEFAULTS = {
  butt_gap: 0.25,
  // butted ends stop this far short of what they meet
  min_spacing: 0.3,
  // V1 enforce_spacing: no two consecutive points closer than this
  pin_d: 2,
  // pin_jig.scad pin_d (printed pin diameter; the press-in hole is 1.6)
  pin_spacing: 2.6,
  // min centre distance between pins: pin_d + 0.6 clearance (V1 value)
  max_pins: 60,
  pin_offset_cap: 2,
  // forming-pin rule for smooth curves; every value below is ASSUMED (no bench evidence), tune on a real jig
  pin_step: 0.25,
  // resampling step, mm
  bend_deg: 15,
  // turn over a window of one pin diameter that counts as "bending" (radius under ~7.6 mm)
  min_bend_deg: 30,
  // a bend turning less than this in total gets no pin
  pin_turn_deg: 50,
  // one pin per this much turn on a long curve (a circle gets 7)
  pin_local_arc: 6,
  // mm of the same wire either side of a pin that counts as "the bend it forms" (3 pin diameters)
  groove_w: 0.53,
  // cad/config.scad slot_w = wire 0.28 + slot_clear 0.25: a pin must not overlap another groove
  max_points: 1200
  // V1 point budget (a warning there, not an error)
};
var key = (p) => p[0].toFixed(3) + "," + p[1].toFixed(3);
var round = (v, d2) => Math.round(v * 10 ** d2) / 10 ** d2 + 0;
function fnum(v, nd = 2) {
  const s2 = v.toFixed(nd).replace(/0+$/, "").replace(/\.$/, "");
  return s2 === "-0" || s2 === "" ? "0" : s2;
}
function stitch(walls) {
  const ids = walls.map((w) => w.id);
  if (walls.length === 1) {
    const w = walls[0], pts = w.points.map((p) => [p[0], p[1]]);
    const closed2 = w.closed || key(pts[0]) === key(pts[pts.length - 1]);
    if (closed2 && key(pts[0]) !== key(pts[pts.length - 1])) pts.push([pts[0][0], pts[0][1]]);
    return { points: pts, closed: closed2 && pts.length > 2, walls: ids };
  }
  const ends = /* @__PURE__ */ new Map();
  walls.forEach((w, i) => {
    for (const p of [w.points[0], w.points[w.points.length - 1]]) ends.set(key(p), [...ends.get(key(p)) ?? [], i]);
  });
  const start = walls.findIndex((w) => (ends.get(key(w.points[0])) ?? []).length === 1);
  let first = 0, flip = false;
  if (start >= 0) first = start;
  else {
    const j = walls.findIndex((w) => (ends.get(key(w.points[w.points.length - 1])) ?? []).length === 1);
    if (j >= 0) {
      first = j;
      flip = true;
    }
  }
  const used = /* @__PURE__ */ new Set([first]);
  const out2 = (flip ? [...walls[first].points].reverse() : walls[first].points).map((p) => [p[0], p[1]]);
  for (; ; ) {
    const tail = key(out2[out2.length - 1]);
    const next = (ends.get(tail) ?? []).find((i) => !used.has(i));
    if (next === void 0) break;
    used.add(next);
    const w = walls[next];
    const seg = key(w.points[0]) === tail ? w.points : [...w.points].reverse();
    for (let i = 1; i < seg.length; i++) out2.push([seg[i][0], seg[i][1]]);
  }
  if (used.size < walls.length) throw new Error("wire walls do not form one continuous chain");
  const closed = out2.length > 2 && key(out2[0]) === key(out2[out2.length - 1]);
  return { points: out2, closed, walls: ids };
}
function scadWires(design2, s2) {
  const byId = new Map(design2.walls.map((w) => [w.id, w]));
  return chainWires(design2, s2).map((c2) => stitch(c2.walls.map((id) => byId.get(id))));
}
function thin2(pts, min) {
  const closed = pts.length > 2 && pts[0][0] === pts[pts.length - 1][0] && pts[0][1] === pts[pts.length - 1][1];
  const out2 = [pts[0]];
  for (let i = 1; i < pts.length - 1; i++) if (Math.hypot(pts[i][0] - out2[out2.length - 1][0], pts[i][1] - out2[out2.length - 1][1]) >= min) out2.push(pts[i]);
  const last = pts[pts.length - 1];
  while (out2.length > 1 && Math.hypot(last[0] - out2[out2.length - 1][0], last[1] - out2[out2.length - 1][1]) < min && !closed) out2.pop();
  out2.push(last);
  return out2;
}
function shortenEnd(pts, atEnd, gap) {
  const p = atEnd ? [...pts].reverse() : [...pts];
  let left = gap, i = 0;
  while (i + 1 < p.length - 1) {
    const d3 = Math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]);
    if (d3 > left) break;
    left -= d3;
    i++;
  }
  const a2 = p[i], b2 = p[Math.min(i + 1, p.length - 1)], d2 = Math.hypot(b2[0] - a2[0], b2[1] - a2[1]);
  if (d2 < 1e-9 || d2 <= left) return pts;
  const t2 = left / d2, np = [a2[0] + (b2[0] - a2[0]) * t2, a2[1] + (b2[1] - a2[1]) * t2];
  const r = [np, ...p.slice(i + 1)];
  return atEnd ? r.reverse() : r;
}
function findPins(wires2, card, D = SCAD_DEFAULTS, wireT = CARD.wire, frames = []) {
  const R = D.pin_d / 2, off = R + wireT / 2, W2 = D.pin_d, thr = D.bend_deg * Math.PI / 180, minT = D.min_bend_deg * Math.PI / 180;
  const need = R + D.groove_w / 2, ang = D.pin_turn_deg * Math.PI / 180;
  const segD = (p, a2, b2) => {
    const dx = b2[0] - a2[0], dy = b2[1] - a2[1], l2 = dx * dx + dy * dy;
    const t2 = l2 ? Math.max(0, Math.min(1, ((p[0] - a2[0]) * dx + (p[1] - a2[1]) * dy) / l2)) : 0;
    return Math.hypot(p[0] - a2[0] - t2 * dx, p[1] - a2[1] - t2 * dy);
  };
  const isClosed = (w) => w.length > 2 && w[0][0] === w[w.length - 1][0] && w[0][1] === w[w.length - 1][1];
  const obstacles = wires2.map((w, i) => ({ id: i, pts: w }));
  frames.forEach((f3, i) => obstacles.push({ id: -1 - i, pts: [[f3[0], f3[1]], [f3[0] + f3[2], f3[1]], [f3[0] + f3[2], f3[1] + f3[3]], [f3[0], f3[1] + f3[3]], [f3[0], f3[1]]] }));
  const far = (c2, skip) => {
    let m = Infinity;
    for (const o of obstacles) if (o.id !== skip) for (let i = 1; i < o.pts.length; i++) m = Math.min(m, segD(c2, o.pts[i - 1], o.pts[i]));
    return m;
  };
  const cands = [];
  wires2.forEach((wire, wi) => {
    const closed = isClosed(wire);
    let len2 = 0;
    for (let i = 1; i < wire.length; i++) len2 += Math.hypot(wire[i][0] - wire[i - 1][0], wire[i][1] - wire[i - 1][1]);
    if (len2 < W2) return;
    const N = closed ? Math.max(8, Math.round(len2 / D.pin_step)) : Math.max(2, Math.ceil(len2 / D.pin_step) + 1);
    const ds = closed ? len2 / N : len2 / (N - 1), S = [];
    let seg = 1, acc = 0, segLen = Math.hypot(wire[1][0] - wire[0][0], wire[1][1] - wire[0][1]);
    for (let i = 0; i < N; i++) {
      const s2 = i * ds;
      while (seg < wire.length - 1 && s2 > acc + segLen) {
        acc += segLen;
        seg++;
        segLen = Math.hypot(wire[seg][0] - wire[seg - 1][0], wire[seg][1] - wire[seg - 1][1]);
      }
      const t2 = segLen ? Math.min(1, Math.max(0, (s2 - acc) / segLen)) : 0;
      S.push([wire[seg - 1][0] + t2 * (wire[seg][0] - wire[seg - 1][0]), wire[seg - 1][1] + t2 * (wire[seg][1] - wire[seg - 1][1])]);
    }
    const h = Math.max(2, Math.round(W2 / 2 / ds)), b2 = Math.max(1, Math.round(0.5 / ds));
    const at = (i) => closed ? S[(i % N + N) % N] : S[Math.min(N - 1, Math.max(0, i))];
    const lo = closed ? -N : 0, hi = closed ? 3 * N : N, ext = [];
    let prev = 0;
    for (let i = lo; i < hi; i++) {
      const p = at(i - b2), q = at(i + b2);
      let a2 = Math.atan2(q[1] - p[1], q[0] - p[0]);
      if (i > lo) a2 += Math.round((prev - a2) / (2 * Math.PI)) * 2 * Math.PI;
      ext.push(a2);
      prev = a2;
    }
    const th = (i) => ext[Math.min(hi - 1, Math.max(lo, i)) - lo];
    const sg = (i) => {
      const w = th(i + h) - th(i - h);
      return Math.abs(w) < thr ? 0 : Math.sign(w);
    };
    const runs = [];
    let start = 0, count = N;
    if (closed) {
      const k = Array.from({ length: N }, (_, i) => i).find((i) => sg(i) !== sg(i - 1));
      if (k === void 0) {
        if (sg(0) !== 0) runs.push({ a: 0, b: N - 1 });
        count = 0;
      } else start = k;
    }
    for (let i = start, a2 = -1; i < start + count + 1; i++) {
      const s2 = i < start + count ? sg(i) : 0;
      if (s2 !== 0 && (a2 < 0 || s2 !== sg(a2))) {
        if (a2 >= 0) runs.push({ a: a2, b: i - 1 });
        a2 = i;
      } else if (s2 === 0 && a2 >= 0) {
        runs.push({ a: a2, b: i - 1 });
        a2 = -1;
      }
    }
    for (const r of runs) {
      const whole = closed && count === 0;
      const T = whole ? th(N) - th(0) : th(r.b + h) - th(r.a - h);
      if (Math.abs(T) < minT) continue;
      const Lb = whole ? len2 : (r.b - r.a + 1) * ds, Rm = Lb / Math.abs(T), Ri = Math.max(Rm - off, 0);
      const nmax = Math.max(1, Math.floor(Ri * Math.abs(T) / D.pin_spacing));
      const n = Math.min(nmax, Math.max(1, Math.round(Math.abs(T) / ang)));
      const th0 = whole ? th(0) : th(r.a - h), sgn = Math.sign(T);
      for (let j = 0; j < n; j++) {
        const target = th0 + T * (j + 0.5) / n;
        let k = r.a - (whole ? 0 : h);
        const kEnd = r.b + (whole ? 0 : h);
        while (k < kEnd && sgn * (th(k) - target) < 0) k++;
        const P = at(k), p0 = at(k - h), p1 = at(k + h);
        const u = [P[0] - p0[0], P[1] - p0[1]], v = [p1[0] - P[0], p1[1] - P[1]];
        const lu = Math.hypot(u[0], u[1]) || 1, lv = Math.hypot(v[0], v[1]) || 1;
        let ins = [v[0] / lv - u[0] / lu, v[1] / lv - u[1] / lu];
        const il = Math.hypot(ins[0], ins[1]);
        if (il < 1e-6) continue;
        ins = [ins[0] / il, ins[1] / il];
        const local = (c3, wantLocal) => {
          let m = Infinity;
          for (let i = 0; i + 1 < N + (closed ? 1 : 0); i++) {
            let da = Math.abs(i + 0.5 - k) * ds;
            if (closed) da = Math.min(da, len2 - da);
            if (da <= D.pin_local_arc === wantLocal) m = Math.min(m, segD(c3, S[i], S[(i + 1) % N]));
          }
          return m;
        };
        const at_d = (d2) => [P[0] + ins[0] * d2, P[1] + ins[1] * d2];
        const cap = D.pin_offset_cap * off;
        let lo2 = 0, hi2 = cap;
        if (local(at_d(cap), true) >= off) {
          for (let it = 0; it < 24; it++) {
            const mid2 = (lo2 + hi2) / 2;
            if (local(at_d(mid2), true) >= off) hi2 = mid2;
            else lo2 = mid2;
          }
        } else hi2 = cap;
        const c2 = at_d(hi2);
        if (!(c2[0] >= R && c2[0] <= card[0] - R && c2[1] >= R && c2[1] <= card[1] - R)) continue;
        if (local(c2, false) < need || far(c2, wi) < need) continue;
        cands.push({ c: c2, prio: Rm + j * 1e-3 + wi * 1e-6 });
      }
    }
  });
  cands.sort((x, y) => x.prio - y.prio);
  const pins = [];
  for (const { c: c2 } of cands) {
    if (pins.length >= D.max_pins) break;
    if (pins.every((q) => Math.hypot(c2[0] - q[0], c2[1] - q[1]) >= D.pin_spacing)) pins.push(c2);
  }
  pins.sort((a2, b2) => b2[1] - a2[1] || a2[0] - b2[0]);
  return pins.map((c2) => [round(c2[0], 2), round(c2[1], 2)]);
}
function patternData(design2, state, name, opts = {}) {
  const { w, h, r, wire, middle_inset: m, window: win } = CARD, o = wire / 2, D = SCAD_DEFAULTS;
  const sx = win.w / design2.window_mm[0], sy = win.h / design2.window_mm[1];
  const toCard = (p) => [win.x + p[0] * sx, h - (win.y + p[1] * sy)];
  const frames = [
    [o, o, w - 2 * o, h - 2 * o, r - o],
    [m, m, w - 2 * m, h - 2 * m, 0],
    [win.x, h - win.y - win.h, win.w, win.h, 0]
  ].map((f3) => f3.map((v) => round(v, 4)));
  const safeName = name.replace(/[^A-Za-z0-9 _.-]/g, "").replace(/--/g, "-") || "pattern";
  if (opts.framesOnly) return { name: safeName, frames, wires: [], pins: [], points: 0 };
  const raw = scadWires(design2, state);
  const endCount = /* @__PURE__ */ new Map();
  for (const wl of design2.walls) {
    if (!state.overrides.get(wl.id) && !(wl.level > state.level)) continue;
    if (wl.closed) continue;
    for (const p of [wl.points[0], wl.points[wl.points.length - 1]]) endCount.set(key(p), (endCount.get(key(p)) ?? 0) + 1);
  }
  const onWindow = (p) => p[0] < 0.3 || p[1] < 0.3 || design2.window_mm[0] - p[0] < 0.3 || design2.window_mm[1] - p[1] < 0.3;
  const wires2 = [];
  for (const sw of raw) {
    let pts = sw.points;
    if (!sw.closed && pts.length >= 2) {
      const butts = (p) => (endCount.get(key(p)) ?? 0) > 1 || onWindow(p);
      if (butts(pts[0])) pts = shortenEnd(pts, false, D.butt_gap);
      if (butts(pts[pts.length - 1])) pts = shortenEnd(pts, true, D.butt_gap);
    }
    let cp = pts.map((p) => toCard(p)).map((p) => [round(p[0], 2), round(p[1], 2)]);
    cp = thin2(cp, D.min_spacing);
    if (cp.length >= 2 && Math.hypot(cp[1][0] - cp[0][0], cp[1][1] - cp[0][1]) > 0) wires2.push(cp);
  }
  wires2.sort((a2, b2) => Math.max(...b2.map((p) => p[1])) - Math.max(...a2.map((p) => p[1])) || Math.min(...a2.map((p) => p[0])) - Math.min(...b2.map((p) => p[0])));
  return { name: safeName, frames, wires: wires2, pins: findPins(wires2, [w, h], SCAD_DEFAULTS, wire, frames), points: wires2.reduce((t2, x) => t2 + x.length, 0) };
}
function patternDataScad(design2, state, name, opts = {}) {
  const d2 = patternData(design2, state, name, opts), pt = (p) => `[${fnum(p[0])},${fnum(p[1])}]`;
  const { w, h } = CARD;
  return [
    "// Cloisonne Master Pattern data - generated by PokeCloisonne V2, do not edit by hand",
    `pattern_name = "${d2.name}";`,
    `pat_card_w = ${fnum(w, 3)}; pat_card_h = ${fnum(h, 3)};          // must equal card_w/card_h in config.scad`,
    "// rectangular frame loops, centre-line geometry: [x, y, w, h, corner_r]",
    "// roles, in this order: outer (perimeter), middle (inset), window (rect)",
    `frame_rects = [ ${d2.frames.map((f3) => "[" + f3.map((v) => fnum(v, 3)).join(",") + "]").join(", ")} ];`,
    "// art wires: centre-line polylines, mm, front view, Y up from the card's lower-left. Closed loops repeat the first point.",
    `// Ends that butt a frame or another wire stop ${fnum(SCAD_DEFAULTS.butt_gap)} mm short of it (groove acts as a length stop).`,
    d2.wires.length ? "wires = [\n" + d2.wires.map((wr) => "  [" + wr.map(pt).join(",") + "]").join(",\n") + "\n];" : "wires = [];",
    "// suggested forming-pin centres for the pin jig (already offset to the inside of each bend)",
    `pins = [ ${d2.pins.map(pt).join(", ")} ];`,
    ""
  ].join("\n");
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/review.ts
var LIMITS = {
  min_cell_mm2: 3,
  // ASSUMED (V1): a smaller cell cannot be filled
  min_width_mm: 1.1,
  // ASSUMED (V1 min gap): wires closer than this leave no room to fill
  tweezers_mm: 5,
  // ASSUMED (V1): a shorter wire is placed with tweezers
  min_radius_mm: 0.8,
  // ASSUMED (V1): a smooth curl tighter than this is hard to form. Sharp folds are easy (bench, owner 2026-12) and never reported
  small_loop_mm: 1.6,
  // ASSUMED: a closed loop whose inscribed circle is narrower than 2 x min_radius_mm cannot be bent freehand
  small_loop_perimeter_mm: 2 * Math.PI * 0.8,
  // ASSUMED: or one shorter than a circle of the minimum bend radius (about 5 mm)
  tight_mm: 0.6
  // length of too-tight bend in one wall before it is worth mentioning
};
var mid = midpoint;
var metricsMemo = /* @__PURE__ */ new WeakMap();
var metrics = (w) => {
  let m = metricsMemo.get(w);
  if (!m) {
    m = pathMetrics(w.points, w.closed, { min_radius_mm: LIMITS.min_radius_mm });
    metricsMemo.set(w, m);
  }
  return m;
};
function inscribedWidth(pts, enough = Infinity) {
  const ring = pts.length > 1 && pts[0][0] === pts[pts.length - 1][0] && pts[0][1] === pts[pts.length - 1][1] ? pts.slice(0, -1) : pts;
  if (ring.length < 3) return 0;
  const n = ring.length;
  const inside = (x, y) => {
    let c2 = false;
    for (let i = 0, j = n - 1; i < n; j = i++) {
      const [xi, yi] = ring[i], [xj, yj] = ring[j];
      if (yi > y !== yj > y && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c2 = !c2;
    }
    return c2;
  };
  const dist = (x, y) => {
    if (!inside(x, y)) return -1;
    let d2 = Infinity;
    for (let i = 0, j = n - 1; i < n; j = i++) {
      const [ax2, ay2] = ring[j], dx = ring[i][0] - ax2, dy = ring[i][1] - ay2, l2 = dx * dx + dy * dy;
      const t2 = l2 ? Math.max(0, Math.min(1, ((x - ax2) * dx + (y - ay2) * dy) / l2)) : 0;
      d2 = Math.min(d2, Math.hypot(x - ax2 - t2 * dx, y - ay2 - t2 * dy));
    }
    return d2;
  };
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of ring) {
    x0 = Math.min(x0, x);
    y0 = Math.min(y0, y);
    x1 = Math.max(x1, x);
    y1 = Math.max(y1, y);
  }
  let best = -1, bx = 0, by = 0;
  const tryAt = (x, y) => {
    const d2 = dist(x, y);
    if (d2 > best) {
      best = d2;
      bx = x;
      by = y;
    }
    return 2 * best >= enough;
  };
  let ax = 0, ay = 0;
  for (const [x, y] of ring) {
    ax += x;
    ay += y;
  }
  if (tryAt(ax / n, ay / n) || tryAt((x0 + x1) / 2, (y0 + y1) / 2)) return 2 * best;
  const step = Math.max(0.04, Math.min(x1 - x0, y1 - y0) / 30);
  for (let x = x0 + step / 2; x < x1; x += step) for (let y = y0 + step / 2; y < y1; y += step) if (tryAt(x, y)) return 2 * best;
  for (let h = step; h > 5e-3; h /= 2) for (const [dx, dy] of [[-1, -1], [0, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [0, 1], [1, 1]]) if (tryAt(bx + dx * h / 2, by + dy * h / 2)) return 2 * best;
  return Math.max(0, 2 * best);
}
function smallLoop(pts, closed) {
  if (!closed || pts.length < 4) return null;
  let perimeter = 0;
  for (let i = 1; i < pts.length; i++) perimeter += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  const width = inscribedWidth(pts, LIMITS.small_loop_mm);
  return width < LIMITS.small_loop_mm || perimeter < LIMITS.small_loop_perimeter_mm ? { width_mm: width, perimeter_mm: perimeter } : null;
}
var smallLoopNote = (l) => `Loop only ${l.width_mm.toFixed(1)} mm across: too small to bend freehand. Wrap it round a pin or drill shank of about that size, or remove it.`;
function review(design2, s2) {
  const groups = cellGroups(design2, s2), info = groupInfo(design2, groups, s2);
  const walls = design2.walls.filter((w) => isWire(w, s2));
  const byId = new Map(design2.walls.map((w) => [w.id, w]));
  const wires2 = chainWires(design2, s2);
  const issues = [];
  const { width: W2, height: H2, mm_per_px: mm, labels } = design2.label_map;
  const mask = new Uint8Array(W2 * H2);
  for (let x = 0; x < W2; x++) mask[x] = mask[(H2 - 1) * W2 + x] = 1;
  for (let y = 0; y < H2; y++) mask[y * W2] = mask[y * W2 + W2 - 1] = 1;
  for (const w of walls) paintLine(mask, W2, H2, w.points.map(([x, y]) => [x / mm, y / mm]), 0.5);
  const d2 = chamfer(mask, W2, H2), widest = /* @__PURE__ */ new Map();
  for (let i = 0; i < d2.length; i++) {
    const g = groups.get(labels[i]);
    if (g !== void 0 && d2[i] > (widest.get(g) ?? 0)) widest.set(g, d2[i]);
  }
  for (const g of info.values()) {
    const width = 2 * (widest.get(g.id) ?? 0) * mm;
    if (g.area_mm2 < LIMITS.min_cell_mm2)
      issues.push({ kind: "small_cell", at: g.at, walls: [], message: `Cell of ${g.area_mm2.toFixed(1)} mm\xB2 may be too small to fill` });
    else if (width < LIMITS.min_width_mm)
      issues.push({ kind: "narrow_cell", at: g.at, walls: [], message: `Cell only ${width.toFixed(1)} mm wide: the wires either side are very close` });
  }
  for (const w of wires2) {
    const first = byId.get(w.walls[0]);
    if (!first.free) {
      let st = null;
      try {
        st = stitch(w.walls.map((id) => byId.get(id)));
      } catch {
      }
      const sl = st && smallLoop(st.points, st.closed);
      if (sl) issues.push({ kind: "small_loop", at: mid(st.points), walls: w.walls, message: smallLoopNote(sl) });
    }
    if (first.free)
      issues.push({ kind: "free_wire", at: mid(first.points), walls: w.walls, message: sagitta(first.points) >= STAND_SAGITTA_MM ? `Free wire, ${w.length_mm.toFixed(0)} mm: curved enough to stand, but it encloses nothing` : `Free wire, ${w.length_mm.toFixed(0)} mm: nearly straight, so it will not stand on its own` });
    else if (w.length_mm < LIMITS.tweezers_mm)
      issues.push({ kind: "short_wire", at: mid(first.points), walls: w.walls, message: `Wire of ${w.length_mm.toFixed(1)} mm needs tweezers` });
  }
  for (const c2 of findCrossings(walls))
    issues.push({ kind: "crossing", at: c2.at, walls: [c2.a, c2.b], message: "Two wires cross here. Wire on edge cannot cross: remove one, or redraw" });
  for (const w of walls) {
    const m = metrics(w);
    if (m.tight_mm >= LIMITS.tight_mm)
      issues.push({ kind: "tight_bend", at: mid(w.points), walls: [w.id], message: `Tight curve: ${m.tight_mm.toFixed(1)} mm of this wire curls tighter than ${LIMITS.min_radius_mm} mm radius (down to ${m.min_radius_mm.toFixed(1)} mm). A sharp fold there is often easier than a tight curl` });
  }
  for (const w of walls)
    if (!w.free && groups.get(w.a) === groups.get(w.b))
      issues.push({ kind: "dangling", at: mid(w.points), walls: [w.id], message: "This wire separates nothing: the cells on both sides are joined elsewhere" });
  return {
    wires: wires2.length,
    wire_mm: wires2.reduce((t2, w) => t2 + w.length_mm, 0),
    cells: info.size,
    free: walls.filter((w) => w.free).length,
    issues,
    flagged: new Set(issues.flatMap((i) => i.kind === "free_wire" || i.kind === "small_loop" ? [] : i.walls)),
    corners: walls.reduce((t2, w) => t2 + metrics(w).corners, 0)
  };
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/kit.ts
var MEET_MM = 0.15;
var segDist = (p, a2, b2) => {
  const dx = b2[0] - a2[0], dy = b2[1] - a2[1], l2 = dx * dx + dy * dy;
  const t2 = l2 ? Math.max(0, Math.min(1, ((p[0] - a2[0]) * dx + (p[1] - a2[1]) * dy) / l2)) : 0;
  return Math.hypot(p[0] - a2[0] - t2 * dx, p[1] - a2[1] - t2 * dy);
};
var pathDist = (p, pts) => {
  let d2 = Infinity;
  for (let i = 1; i < pts.length; i++) d2 = Math.min(d2, segDist(p, pts[i - 1], pts[i]));
  return d2;
};
function kitWires(design2, s2) {
  const byId = new Map(design2.walls.map((w) => [w.id, w]));
  const [WW, WH] = design2.window_mm;
  const chains = chainWires(design2, s2).map((c2) => {
    const walls = c2.walls.map((id) => byId.get(id)), st = stitch(walls);
    const longest = walls.reduce((a2, b2) => b2.length_mm > a2.length_mm ? b2 : a2);
    const ends = /* @__PURE__ */ new Map();
    for (const wl of walls) if (!wl.closed) for (const p of [wl.points[0], wl.points[wl.points.length - 1]]) {
      const k = p[0].toFixed(3) + "," + p[1].toFixed(3);
      ends.set(k, (ends.get(k) ?? 0) + 1);
    }
    const loop = walls.every((wl) => wl.closed) || [...ends.values()].every((x) => x % 2 === 0);
    return { c: c2, st, kind: walls[0].free ? "free" : loop ? "loop" : "open", at: midpoint(longest.points) };
  });
  const N = chains.length;
  const raw = chains.map((ch, i) => {
    if (ch.st.closed) return null;
    const pts = ch.st.points;
    const meet = (p) => {
      if (p[0] <= MEET_MM || p[1] <= MEET_MM || p[0] >= WW - MEET_MM || p[1] >= WH - MEET_MM) return { to: "frame" };
      let best = null;
      for (let j = 0; j < N; j++) {
        if (j === i) continue;
        const o = chains[j].st, d2 = pathDist(p, o.points);
        if (d2 > MEET_MM) continue;
        const through = o.closed || Math.hypot(p[0] - o.points[0][0], p[1] - o.points[0][1]) > MEET_MM && Math.hypot(p[0] - o.points[o.points.length - 1][0], p[1] - o.points[o.points.length - 1][1]) > MEET_MM;
        if (!best || through && !best.through || through === best.through && d2 < best.d) best = { j, through, d: d2 };
      }
      return best ? { to: "wire", j: best.j, through: best.through } : { to: "free" };
    };
    return [meet(pts[0]), meet(pts[pts.length - 1])];
  });
  const deps = raw.map((r) => new Set((r ?? []).flatMap((e2) => e2.to === "wire" && e2.through ? [e2.j] : [])));
  const reach = (from, remaining2) => {
    const seen = /* @__PURE__ */ new Set(), stack = [...deps[from]].filter((j) => remaining2.has(j));
    while (stack.length) {
      const j = stack.pop();
      if (j === from) return true;
      if (seen.has(j)) continue;
      seen.add(j);
      for (const k of deps[j]) if (remaining2.has(k)) stack.push(k);
    }
    return false;
  };
  const level = new Array(N).fill(0), remaining = new Set(chains.keys());
  for (let lv = 1; remaining.size; lv++) {
    let ready = [...remaining].filter((i) => [...deps[i]].every((j) => !remaining.has(j)));
    if (!ready.length) {
      const cyc = [...remaining].filter((i) => reach(i, remaining));
      ready = [(cyc.length ? cyc : [...remaining]).reduce((a2, b2) => chains[b2].c.length_mm > chains[a2].c.length_mm ? b2 : a2)];
    }
    for (const i of ready) {
      level[i] = lv;
      remaining.delete(i);
    }
  }
  const order = chains.map((_, i) => i).sort((a2, b2) => level[a2] - level[b2] || Number(chains[b2].st.closed) - Number(chains[a2].st.closed) || chains[b2].c.length_mm - chains[a2].c.length_mm || a2 - b2);
  const num = new Map(order.map((i, k) => [i, k + 1]));
  return order.map((i) => {
    const ch = chains[i], r = raw[i];
    const to = (e2) => e2.to === "wire" ? { to: "wire", n: num.get(e2.j), through: e2.through } : e2;
    return {
      n: num.get(i),
      length_mm: ch.c.length_mm,
      kind: ch.kind,
      at: ch.at,
      walls: ch.c.walls,
      points: ch.st.points,
      closed: ch.st.closed,
      ends: r ? [to(r[0]), to(r[1])] : null,
      folds: pathMetrics(ch.st.points, ch.st.closed, { min_radius_mm: LIMITS.min_radius_mm }).corners,
      small_loop: smallLoop(ch.st.points, ch.st.closed),
      ...(({ sizes, gentle }) => ({ curves: sizes, gentle }))(postSizes(ch.st.points, ch.st.closed))
    };
  });
}
var POST_SIZES = [1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20];
var GENTLE_RADIUS_MM = 10;
var nearestPost = (centreRadius) => {
  const d2 = 2 * (centreRadius - CARD.wire / 2);
  return POST_SIZES.reduce((best, s2) => Math.abs(s2 - d2) < Math.abs(best - d2) ? s2 : best, POST_SIZES[0]);
};
function evenSamples(pts, step, closed) {
  let total = 0;
  for (let i = 1; i < pts.length; i++) total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  if (total < step * 4) return [];
  const n = Math.round(total / step), ds = total / n, out2 = [];
  let seg = 1, acc = 0, segLen = Math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]);
  for (let i = 0; i <= n; i++) {
    const s2 = i * ds;
    while (seg < pts.length - 1 && s2 > acc + segLen) {
      acc += segLen;
      seg++;
      segLen = Math.hypot(pts[seg][0] - pts[seg - 1][0], pts[seg][1] - pts[seg - 1][1]);
    }
    const t2 = segLen ? Math.min(1, Math.max(0, (s2 - acc) / segLen)) : 0;
    out2.push([pts[seg - 1][0] + t2 * (pts[seg][0] - pts[seg - 1][0]), pts[seg - 1][1] + t2 * (pts[seg][1] - pts[seg - 1][1])]);
  }
  if (closed) out2.pop();
  return out2;
}
function curveRuns(points, closed) {
  const STEP2 = 0.1, K = 5, M = 10, SMOOTH = 3;
  const S = evenSamples(points, STEP2, closed), N = S.length;
  if (N < 2 * M + 3) return [];
  const idx = (i) => closed ? (i % N + N) % N : i;
  const valid = (i, r) => closed || i - r >= 0 && i + r < N;
  const th = new Array(N).fill(NaN), turn = new Array(N).fill(0);
  for (let i = 0; i < N; i++) {
    if (!valid(i, K)) continue;
    const a2 = S[idx(i - K)], b2 = S[idx(i + K)];
    th[i] = Math.atan2(b2[1] - a2[1], b2[0] - a2[0]);
  }
  const wrap = (x) => {
    while (x > Math.PI) x -= 2 * Math.PI;
    while (x < -Math.PI) x += 2 * Math.PI;
    return x;
  };
  for (let i = 0; i < N; i++) {
    if (!valid(i, K)) continue;
    const a2 = S[idx(i - K)], p = S[i], b2 = S[idx(i + K)];
    const ux = p[0] - a2[0], uy = p[1] - a2[1], vx = b2[0] - p[0], vy = b2[1] - p[1], lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy);
    turn[i] = lu && lv ? Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / (lu * lv)))) : 0;
  }
  const fold = new Array(N).fill(false);
  const lim = 45 * Math.PI / 180;
  for (let i = 0; i < N; i++) if (turn[i] > lim) for (let d2 = -K; d2 <= K; d2++) {
    const j = closed ? idx(i + d2) : i + d2;
    if (j >= 0 && j < N) fold[j] = true;
  }
  const kap = new Array(N).fill(0), known = new Array(N).fill(false);
  for (let i = 0; i < N; i++) {
    if (!valid(i, K + M)) continue;
    const t0 = th[idx(i - M)], t1 = th[idx(i + M)];
    if (Number.isNaN(t0) || Number.isNaN(t1)) continue;
    let d2 = 0;
    for (let j = i - M; j < i + M; j++) d2 += wrap(th[idx(j + 1)] - th[idx(j)]);
    kap[i] = d2 / (2 * M * STEP2);
    known[i] = true;
  }
  const sm = kap.map((_, i) => {
    let t2 = 0, c2 = 0;
    for (let d2 = -SMOOTH; d2 <= SMOOTH; d2++) {
      const j = closed ? idx(i + d2) : i + d2;
      if (j >= 0 && j < N && known[j]) {
        t2 += kap[j];
        c2++;
      }
    }
    return c2 ? t2 / c2 : 0;
  });
  const cls = (i) => !known[i] || fold[i] || Math.abs(sm[i]) < 1e-3 ? 0 : Math.sign(sm[i]);
  let start = 0;
  if (closed) {
    const k = Array.from({ length: N }, (_, i) => i).find((i) => cls(i) !== cls(idx(i - 1)));
    if (k !== void 0) start = k;
  }
  const runs = [];
  let cur = [];
  for (let n = 0; n < N; n++) {
    const i = closed ? (start + n) % N : n, c2 = cls(i);
    if (c2 !== 0 && cur.length && cls(cur[cur.length - 1]) !== c2) {
      runs.push(cur);
      cur = [];
    }
    if (c2 !== 0) cur.push(i);
    else if (cur.length) {
      runs.push(cur);
      cur = [];
    }
  }
  if (cur.length) runs.push(cur);
  const out2 = [];
  const median = (v) => {
    const a2 = [...v].sort((x, y) => x - y);
    return a2[Math.floor(a2.length / 2)];
  };
  for (const run of runs) {
    const R = run.map((i) => 1 / Math.abs(sm[i]));
    const groups = [];
    let g = [], pend = [], sum = 0;
    for (let q = 0; q < run.length; q++) {
      const r = R[q];
      if (!g.length) {
        g.push(q);
        sum = r;
        continue;
      }
      const mean = sum / g.length;
      if (r / mean <= 1.4 && r / mean >= 1 / 1.4) {
        for (const x of pend) {
          g.push(x);
          sum += R[x];
        }
        pend = [];
        g.push(q);
        sum += r;
      } else {
        pend.push(q);
        if (pend.length >= 5) {
          groups.push(g);
          g = pend;
          sum = g.reduce((t2, x) => t2 + R[x], 0);
          pend = [];
        }
      }
    }
    for (const x of pend) g.push(x);
    if (g.length) groups.push(g);
    for (const gr of groups) {
      const len2 = gr.length * STEP2, rad = median(gr.map((q) => R[q])), turnRad = len2 / rad;
      if (len2 < 1.2 || turnRad < 20 * Math.PI / 180) continue;
      out2.push({ radius_mm: rad, post_mm: nearestPost(rad), length_mm: len2, turn_deg: turnRad * 180 / Math.PI, sign: sm[run[gr[0]]] > 0 ? 1 : -1 });
    }
  }
  return out2;
}
function postSizes(points, closed) {
  const runs = curveRuns(points, closed);
  const tight = runs.filter((r) => r.radius_mm <= GENTLE_RADIUS_MM);
  const arc = /* @__PURE__ */ new Map();
  for (const r of tight) arc.set(r.post_mm, (arc.get(r.post_mm) ?? 0) + r.length_mm);
  const sizes = [...arc.entries()].sort((a2, b2) => b2[1] - a2[1]).slice(0, 3).map(([s2]) => s2).sort((a2, b2) => a2 - b2);
  const gentleTurn = runs.filter((r) => r.radius_mm > GENTLE_RADIUS_MM).reduce((t2, r) => t2 + r.turn_deg, 0);
  return { sizes, gentle: !sizes.length && gentleTurn > 15 };
}
var mmText = (x) => String(x);
function curveText(sizes, gentle) {
  if (!sizes.length) return gentle ? "Gentle curve: shape it by hand." : "";
  const list = sizes.length === 1 ? mmText(sizes[0]) + " mm" : sizes.slice(0, -1).map((s2) => mmText(s2) + " mm").join(", ") + " and " + mmText(sizes[sizes.length - 1]) + " mm";
  return `Curves: about ${list} across (round a drill shank or post of that size).`;
}
var frameLengths = () => {
  const { w, h, r, wire, middle_inset: m, window: win } = CARD, o = wire / 2, ro = r - o;
  return [
    ["Outer frame", 2 * (w - 2 * o - 2 * ro) + 2 * (h - 2 * o - 2 * ro) + 2 * Math.PI * ro],
    ["Middle frame", 2 * (w - 2 * m) + 2 * (h - 2 * m)],
    ["Window frame", 2 * win.w + 2 * win.h]
  ];
};
var pad = (s2, n) => String(s2).padStart(n);
function cutList(name, wires2) {
  const frames = frameLengths(), art = wires2.reduce((t2, w) => t2 + w.length_mm, 0), fr = frames.reduce((t2, f3) => t2 + f3[1], 0);
  return [
    `CUT LIST - ${name}`,
    `Wire: flat, ${CARD.wire} mm thick, on edge. Lengths are along the wire centre-line in millimetres.`,
    `They are measured on the drawn pattern. Cut each piece a little long and trim to fit.`,
    ``,
    `FRAMES`,
    ...frames.map(([n, l]) => `  ${n.padEnd(14)} ${pad(l.toFixed(1), 7)} mm   closed loop`),
    ``,
    `ART WIRES, in a suggested order (large shapes before the pieces that butt against them).`,
    `The numbers are the same on master_pattern.svg, template_print.svg, build_sheet.html and in the guides.`,
    `Working section by section instead is fine.`,
    ...wires2.map((w) => `  W${String(w.n).padEnd(4)} ${pad(w.length_mm.toFixed(1), 7)} mm   ${w.kind === "loop" ? "closed loop" : w.kind === "free" ? "free wire (touches no other wire)" : "open, butts against other wires"}${w.length_mm < LIMITS.tweezers_mm ? "   tweezers" : ""}${w.small_loop ? "   small loop" : ""}`),
    ``,
    `TOTAL  frames ${fr.toFixed(0)} mm + art ${art.toFixed(0)} mm = ${(fr + art).toFixed(0)} mm of wire, ${wires2.length + 3} pieces`,
    ``
  ].join("\n");
}
function reportText(name, rv2, wires2, notes) {
  const count = (k) => rv2.issues.filter((i) => i.kind === k).length;
  const lens = wires2.map((w) => w.length_mm);
  return [
    `MANUFACTURABILITY REPORT - ${name}`,
    ``,
    `Built by stamping the pattern onto the blank (transfer stamp and registration tray) and placing each wire on its`,
    `stamped line, section by section. See manufacturing/assembly_guide.md.`,
    ``,
    `Art wires ${rv2.wires}, total ${rv2.wire_mm.toFixed(0)} mm. Cells to fill ${rv2.cells}. Free wires ${rv2.free}.`,
    `Longest wire ${lens.length ? Math.max(...lens).toFixed(0) : 0} mm, shortest ${lens.length ? Math.min(...lens).toFixed(1) : 0} mm.`,
    ``,
    `CHECKS (limits are assumptions carried over from V1; the owner's bench build did not test them)`,
    `  Cells under ${LIMITS.min_cell_mm2} mm2 (may be too small to fill) ........ ${count("small_cell")}`,
    `  Cells under ${LIMITS.min_width_mm} mm wide (wires very close) ............ ${count("narrow_cell")}`,
    `  Wires under ${LIMITS.tweezers_mm} mm (tweezers) .......................... ${count("short_wire")}`,
    `  Free wires (enclose nothing, touch no other wire) ..... ${count("free_wire")}`,
    `  Wires that separate nothing ........................... ${count("dangling")}`,
    `  Wires that cross ...................................... ${count("crossing")}`,
    `  Curves tighter than ${LIMITS.min_radius_mm} mm radius ...................... ${count("tight_bend")}`,
    `  Small loops, too small to bend freehand (for information only) ... ${count("small_loop")}`,
    `  Sharp folds (for information) ......................... ${rv2.corners}`,
    ``,
    `NOT CHECKED IN THIS VERSION`,
    `  Wires closer than the fill limit that do not form a cell, glue amount, curing and filling,`,
    `  assembly effort and time. Look the pattern over before cutting wire.`,
    ``,
    ...rv2.issues.length ? [`DETAIL`, ...rv2.issues.map((i) => `  at (${i.at[0].toFixed(1)}, ${i.at[1].toFixed(1)}) mm in the art window: ${i.message}`), ``] : [],
    ...notes.length ? [`SOURCE NOTES`, ...notes.map((n) => `  ${n}`), ``] : []
  ].join("\n");
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/sheet.ts
var MAP_SCALE = 3;
var MAP_MARGIN = 9;
var LABEL_FS = 3.4;
var ROW_PAD = 3.5;
var esc = (s2) => String(s2).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
var f = (x, d2 = 2) => (Number.isFinite(x) ? x : 0).toFixed(d2);
var len = (pts) => {
  let t2 = 0;
  for (let i = 1; i < pts.length; i++) t2 += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  return t2;
};
function pointAt(pts, t2) {
  const total = len(pts), target = Math.max(0, Math.min(1, t2)) * total;
  let run = 0;
  for (let i = 1; i < pts.length; i++) {
    const dx = pts[i][0] - pts[i - 1][0], dy = pts[i][1] - pts[i - 1][1], seg = Math.hypot(dx, dy);
    if (seg > 0 && (run + seg >= target || i === pts.length - 1)) {
      const u = (target - run) / seg;
      return { p: [pts[i - 1][0] + u * dx, pts[i - 1][1] + u * dy], dir: [dx / seg, dy / seg] };
    }
    run += seg;
  }
  return { p: pts[0] ?? [0, 0], dir: [1, 0] };
}
function resample2(pts, step, closed) {
  const total = len(pts);
  if (total < step) return pts.slice();
  const n = Math.max(2, Math.round(total / step)), out2 = [];
  for (let i = 0; i <= n; i++) out2.push(pointAt(pts, i / n).p);
  if (closed) out2.pop();
  return out2;
}
function foldPoints(pts, closed, count) {
  if (count <= 0 || pts.length < 3) return [];
  const STEP2 = 0.1, k = 10, S = resample2(pts, STEP2, closed), N = S.length;
  const turn = new Array(N).fill(0), outv = new Array(N).fill([0, 0]);
  for (let i = 0; i < N; i++) {
    let a2, b2;
    if (closed) {
      a2 = (i - k + N * 4) % N;
      b2 = (i + k) % N;
    } else {
      const ke = Math.min(k, i, N - 1 - i);
      if (ke < 5) continue;
      a2 = i - ke;
      b2 = i + ke;
    }
    const ux = S[i][0] - S[a2][0], uy = S[i][1] - S[a2][1], vx = S[b2][0] - S[i][0], vy = S[b2][1] - S[i][1];
    const lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy);
    if (lu < 1e-9 || lv < 1e-9) continue;
    turn[i] = Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / (lu * lv))));
    let ox = ux / lu - vx / lv, oy = uy / lu - vy / lv;
    const lo = Math.hypot(ox, oy);
    if (lo < 1e-6) {
      ox = ux / lu;
      oy = uy / lu;
    } else {
      ox /= lo;
      oy /= lo;
    }
    outv[i] = [ox, oy];
  }
  const thr = 55 * Math.PI / 180, peaks = [];
  let cluster = [];
  const flush = () => {
    if (cluster.length) {
      peaks.push(cluster.reduce((m, i) => turn[i] > turn[m] ? i : m));
      cluster = [];
    }
  };
  for (let i = 0; i < N; i++) {
    if (turn[i] > thr) cluster.push(i);
    else flush();
  }
  flush();
  return peaks.sort((x, y) => turn[y] - turn[x]).slice(0, count).map((i) => ({ at: S[i], out: outv[i] }));
}
var rectSegDist = (x0, y0, x1, y1, a2, b2) => {
  const inR = (p) => p[0] >= x0 && p[0] <= x1 && p[1] >= y0 && p[1] <= y1;
  if (inR(a2) || inR(b2)) return 0;
  const pr = (p) => [Math.max(x0, Math.min(x1, p[0])), Math.max(y0, Math.min(y1, p[1]))];
  const dPt = (p, s2, e2) => {
    const dx = e2[0] - s2[0], dy = e2[1] - s2[1], l2 = dx * dx + dy * dy, t2 = l2 ? Math.max(0, Math.min(1, ((p[0] - s2[0]) * dx + (p[1] - s2[1]) * dy) / l2)) : 0;
    return Math.hypot(p[0] - s2[0] - t2 * dx, p[1] - s2[1] - t2 * dy);
  };
  const ccw = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
  const corners = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  let d2 = Math.min(Math.hypot(a2[0] - pr(a2)[0], a2[1] - pr(a2)[1]), Math.hypot(b2[0] - pr(b2)[0], b2[1] - pr(b2)[1]));
  for (let i = 0; i < 4; i++) {
    const c2 = corners[i], c22 = corners[(i + 1) % 4];
    d2 = Math.min(d2, dPt(c2, a2, b2));
    if (ccw(c2, c22, a2) * ccw(c2, c22, b2) < 0 && ccw(a2, b2, c2) * ccw(a2, b2, c22) < 0) return 0;
  }
  return d2;
};
var LABEL_GAP = 0.8;
function placeLabels(wires2, bounds, fs = LABEL_FS) {
  const segs = [];
  for (const w of wires2) for (let i = 1; i < w.pts.length; i++) segs.push([w.pts[i - 1], w.pts[i], w.n]);
  const cross = (p, q, a2, b2) => {
    const o = (u, v, t2) => (v[0] - u[0]) * (t2[1] - u[1]) - (v[1] - u[1]) * (t2[0] - u[0]);
    return o(p, q, a2) * o(p, q, b2) < 0 && o(a2, b2, p) * o(a2, b2, q) < 0;
  };
  const out2 = [];
  const hh = fs * 0.5 + 0.1;
  const fracs = [0.5, 0.35, 0.65, 0.2, 0.8, 0.08, 0.92];
  const dists = [0, 2.5, 4.5, 7, 10, 14, 19, 26];
  const angles = [90, -90, 45, -45, 135, -135, 0, 180];
  for (const w of [...wires2].sort((a2, b2) => a2.n - b2.n)) {
    const text = String(w.n), bw = text.length * fs * 0.62 + 0.8, bh = fs * 0.9 + 0.2;
    const cands = [];
    for (const d2 of dists) for (const t2 of fracs) {
      const { p, dir } = pointAt(w.pts, t2);
      for (const deg of angles) {
        const a2 = deg * Math.PI / 180, dx = dir[0] * Math.cos(a2) - dir[1] * Math.sin(a2), dy = dir[0] * Math.sin(a2) + dir[1] * Math.cos(a2);
        const reach = Math.abs(dx) * bw / 2 + Math.abs(dy) * hh + 1.2 + d2;
        cands.push({ cx: p[0] + dx * reach, cy: p[1] + dy * reach, ax: p[0], ay: p[1] });
      }
    }
    const ok = (c2, clear, noCross) => {
      const x0 = c2.cx - bw / 2, x1 = c2.cx + bw / 2, y0 = c2.cy - bh / 2, y1 = c2.cy + bh / 2;
      if (x0 < bounds.x0 || x1 > bounds.x1 || y0 < bounds.y0 || y1 > bounds.y1) return false;
      for (const l of out2) if (x0 < l.x + l.w / 2 + LABEL_GAP && x1 > l.x - l.w / 2 - LABEL_GAP && y0 < l.y + l.h / 2 + LABEL_GAP && y1 > l.y - l.h / 2 - LABEL_GAP) return false;
      if (noCross) {
        const ex = Math.max(x0, Math.min(x1, c2.ax)), ey = Math.max(y0, Math.min(y1, c2.ay));
        for (const [a2, b2, n] of segs) if (n !== w.n && cross([c2.ax, c2.ay], [ex, ey], a2, b2)) return false;
      }
      for (const [a2, b2] of segs) {
        if (Math.min(a2[0], b2[0]) > x1 + clear || Math.max(a2[0], b2[0]) < x0 - clear || Math.min(a2[1], b2[1]) > y1 + clear || Math.max(a2[1], b2[1]) < y0 - clear) continue;
        if (rectSegDist(x0, y0, x1, y1, a2, b2) < clear) return false;
      }
      return true;
    };
    let pick;
    for (const [clear, nc] of [[1, true], [0.6, true], [0.3, true], [1, false], [0.6, false], [0.3, false]]) {
      pick = cands.find((c2) => ok(c2, clear, nc));
      if (pick) break;
    }
    pick ??= cands[0] ?? { cx: bounds.x0 + bw, cy: bounds.y0 + bh, ax: bounds.x0, ay: bounds.y0 };
    out2.push({ n: w.n, x: pick.cx, y: pick.cy, w: bw, h: bh, ax: pick.ax, ay: pick.ay });
  }
  return out2;
}
function wireDrawing(w) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of w.points) {
    x0 = Math.min(x0, x);
    y0 = Math.min(y0, y);
    x1 = Math.max(x1, x);
    y1 = Math.max(y1, y);
  }
  if (!Number.isFinite(x0)) {
    x0 = y0 = 0;
    x1 = y1 = 1;
  }
  const width = Math.max(14, x1 - x0 + 2 * ROW_PAD), height = Math.max(10, y1 - y0 + 2 * ROW_PAD);
  const ox = (width - (x1 - x0)) / 2 - x0, oy = (height - (y1 - y0)) / 2 - y0;
  const P = (p) => `${f(p[0] + ox)} ${f(p[1] + oy)}`;
  const d2 = w.points.map((p, i) => `${i ? "L" : "M"}${P(p)}`).join("");
  const parts = [`<rect x="0" y="0" width="${f(width)}" height="${f(height)}" fill="none" stroke="#ccc" stroke-width="0.15" stroke-dasharray="1 1"/>`];
  parts.push(`<path d="${d2}" fill="none" stroke="#222" stroke-width="0.5" stroke-linecap="round" stroke-linejoin="round"/>`);
  for (const fo of foldPoints(w.points, w.closed, w.folds)) {
    const a3 = [fo.at[0] + fo.out[0] * 0.7, fo.at[1] + fo.out[1] * 0.7], b2 = [fo.at[0] + fo.out[0] * 2.3, fo.at[1] + fo.out[1] * 2.3];
    parts.push(`<path class="fold" d="M${P(a3)}L${P(b2)}" stroke="#c0392b" stroke-width="0.45" stroke-linecap="round"/>`);
  }
  const a2 = pointAt(w.points, w.closed ? 0.25 : 0.4), ang = Math.atan2(a2.dir[1], a2.dir[0]) * 180 / Math.PI;
  parts.push(`<path class="arrow" d="M-1.1 -1.1L1.3 0L-1.1 1.1Z" fill="#1a3fb0" transform="translate(${P(a2.p)}) rotate(${f(ang, 1)})"/>`);
  parts.push(`<circle class="start" cx="${f(w.points[0][0] + ox)}" cy="${f(w.points[0][1] + oy)}" r="0.95" fill="#111"/>`);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" class="wiredraw" width="${f(width)}mm" height="${f(height)}mm" viewBox="0 0 ${f(width)} ${f(height)}" role="img" aria-label="Wire ${w.n} at true size">${parts.join("")}</svg>`;
  return { svg, width, height, box: { x0, y0, x1, y1 } };
}
var endText = (e2) => e2.to === "frame" ? "on the frame" : e2.to === "free" ? "free end" : e2.through ? `against W${e2.n}` : `meets the end of W${e2.n}`;
function endsText(w) {
  if (w.closed || !w.ends) return "Closed loop: join it at the dot.";
  const [s2, e2] = w.ends;
  if (s2.to === "free" && e2.to === "free") return "Both ends free: it touches no other wire.";
  return `Starts (dot) ${endText(s2)}. Ends (arrow side) ${endText(e2)}.`;
}
var bar = () => `<svg xmlns="http://www.w3.org/2000/svg" class="bar" width="50mm" height="7mm" viewBox="0 0 50 7" role="img" aria-label="50 mm check bar"><rect x="0" y="0" width="50" height="2.2" fill="#111"/>${[0, 10, 20, 30, 40, 50].map((x) => `<path d="M${x} 2.2v2.4" stroke="#111" stroke-width="0.25"/>`).join("")}<text x="0" y="6.6" font-size="2.2" font-family="Arial,sans-serif">0</text><text x="25" y="6.6" font-size="2.2" font-family="Arial,sans-serif" text-anchor="middle">25</text><text x="50" y="6.6" font-size="2.2" font-family="Arial,sans-serif" text-anchor="end">50 mm</text></svg>`;
function mapSvg(wires2, design2) {
  const [ww, wh] = design2.window_mm, S = MAP_SCALE, M = MAP_MARGIN, W2 = ww * S, H2 = wh * S;
  const mp = (p) => [p[0] * S, p[1] * S];
  const mapped = wires2.map((w) => ({ n: w.n, pts: w.points.map(mp), closed: w.closed }));
  const labels = placeLabels(mapped, { x0: -M, y0: -M, x1: W2 + M, y1: H2 + M });
  const paths = mapped.map((w) => `<path d="${w.pts.map((p, i) => `${i ? "L" : "M"}${f(p[0])} ${f(p[1])}`).join("")}"/>`).join("");
  const labs = labels.map((l) => {
    const ex = Math.max(l.x - l.w / 2, Math.min(l.x + l.w / 2, l.ax)), ey = Math.max(l.y - l.h / 2, Math.min(l.y + l.h / 2, l.ay));
    return `<g class="lab" data-n="${l.n}" data-x="${f(l.x)}" data-y="${f(l.y)}" data-w="${f(l.w)}" data-h="${f(l.h)}"><circle cx="${f(l.ax)}" cy="${f(l.ay)}" r="0.55" fill="#1a3fb0"/><path d="M${f(l.ax)} ${f(l.ay)}L${f(ex)} ${f(ey)}" stroke="#1a3fb0" stroke-width="0.25"/><text x="${f(l.x)}" y="${f(l.y)}">${l.n}</text></g>`;
  }).join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" class="map" width="${f(W2 + 2 * M)}mm" height="${f(H2 + 2 * M)}mm" viewBox="${-M} ${-M} ${f(W2 + 2 * M)} ${f(H2 + 2 * M)}" role="img" aria-label="Wire map, art window enlarged 3 times"><rect x="0" y="0" width="${f(W2)}" height="${f(H2)}" fill="none" stroke="#bbb" stroke-width="0.4" stroke-dasharray="2 1.5"/><g fill="none" stroke="#7a5a05" stroke-width="0.7" stroke-linecap="round" stroke-linejoin="round">${paths}</g><g font-family="Arial,Helvetica,sans-serif" font-size="${LABEL_FS}" font-weight="700" fill="#1a3fb0" text-anchor="middle" dominant-baseline="central">${labs}</g></svg>`;
}
function wireRow(w) {
  const d2 = wireDrawing(w);
  const bits = [];
  bits.push(`<div class="cut"><b>Cut ${f(w.length_mm, 1)} mm</b> along the centre-line. Cut it a little long and trim to the template.</div>`);
  bits.push(`<div>${esc(endsText(w))}</div>`);
  bits.push(`<div>${w.folds ? `<b>${w.folds} sharp fold${w.folds === 1 ? "" : "s"}</b> (red ticks).` : "No sharp folds."}</div>`);
  const curves = curveText(w.curves, w.gentle);
  if (curves) bits.push(`<div class="curves">${esc(curves)}</div>`);
  if (w.length_mm < LIMITS.tweezers_mm) bits.push(`<div class="note">Under ${LIMITS.tweezers_mm} mm: handle with tweezers.</div>`);
  if (w.small_loop) bits.push(`<div class="note small-loop">${esc(smallLoopNote(w.small_loop))}</div>`);
  return `<div class="row wire" data-n="${w.n}"><div class="num">${w.n}</div><div class="pic">${d2.svg}</div><div class="txt">${bits.join("")}<div class="tick"><span class="box"></span> placed</div></div></div>`;
}
function frameRow(name, mm, i) {
  const icon = `<svg xmlns="http://www.w3.org/2000/svg" class="frameicon" width="26mm" height="16mm" viewBox="0 0 26 16" role="img" aria-label="${esc(name)}, not to scale"><rect x="${3 + i * 2}" y="${3 + i * 1.5}" width="${20 - i * 4}" height="${10 - i * 3}" rx="${i === 0 ? 2 : 0}" fill="none" stroke="#222" stroke-width="0.5"/></svg>`;
  return `<div class="row frame"><div class="num">F${i + 1}</div><div class="pic">${icon}</div><div class="txt"><div class="cut"><b>${esc(name)}: cut ${f(mm, 1)} mm</b></div><div>Closed loop. Wrap it round the frame mandrel (notch ${i + 1}), butt the two ends and slide it off. Check it against the stamped line.</div><div class="tick"><span class="box"></span> formed</div></div></div>`;
}
var CSS = `
@page{margin:10mm}
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact;background:#fff}
body{font:10pt/1.35 Arial,Helvetica,sans-serif;color:#111;background:#fff;margin:0 auto;width:188mm}
@media screen{body{padding:6mm 0}}
h1{font-size:17pt;margin:0 0 1mm}
h2{font-size:12pt;margin:5mm 0 2mm;break-after:avoid}
p{margin:0 0 2mm}
.head{display:flex;justify-content:space-between;align-items:flex-end;gap:6mm;border-bottom:0.4mm solid #111;padding-bottom:3mm;break-inside:avoid}
.sub{color:#444}
.map{display:block;margin:0 auto}
.lab text{paint-order:stroke;stroke:#fff;stroke-width:0.8;stroke-linejoin:round}
.cap{font-size:9pt;color:#444;break-inside:avoid}
.row{display:grid;grid-template-columns:14mm 56mm 1fr;gap:3mm;padding:2mm 0;border-top:0.25mm solid #bbb;break-inside:avoid;page-break-inside:avoid}
.num{font-size:20pt;font-weight:700;color:#1a3fb0;line-height:1;padding-top:1mm}
.pic{min-height:10mm}
.txt>div{margin:0 0 1mm}
.cut b{font-size:11pt}
.note{color:#7a2a00}
.curves{color:#555;font-size:9pt}
.small-loop{border-left:1mm solid #c0392b;padding-left:2mm}
.tick{margin-top:2mm}
.box{display:inline-block;width:5mm;height:5mm;border:0.4mm solid #111;vertical-align:middle;margin-right:2mm}
.notes{break-inside:avoid;margin-top:6mm}
.ruled{height:8mm;border-bottom:0.25mm solid #888}
.ruled span{font-size:8.5pt;color:#555}
`;
function buildSheet(name, date, wires2, design2, _state) {
  const ordered = [...wires2].sort((a2, b2) => a2.n - b2.n);
  const frames = frameLengths();
  const total = ordered.reduce((t2, w) => t2 + w.length_mm, 0);
  const small = ordered.filter((w) => w.small_loop).length;
  const html = [];
  html.push(`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Build sheet - ${esc(name)}</title><style>${CSS}</style></head><body>`);
  html.push(`<div class="head"><div><h1>${esc(name)}: build sheet</h1><div class="sub">${esc(date)} &middot; ${ordered.length} art wire${ordered.length === 1 ? "" : "s"}, ${f(total, 0)} mm, and 3 frame loops</div><p><b>Print at 100 % (no scaling).</b> Check the 50 mm bar with a ruler before you cut anything.</p></div><div>${bar()}</div></div>`);
  html.push(`<h2>Wire map</h2>`);
  html.push(mapSvg(ordered, design2));
  html.push(`<p class="cap">The art window enlarged 3 times, as the card looks from the front. The number beside each wire is its name on this sheet, the cut list and the guides. The numbers run in a suggested order, large shapes before the pieces that butt against them, but working section by section is fine. The dot shows which wire a number belongs to. Nothing is numbered on the stamped card: match each wire to the stamped line.</p>`);
  html.push(`<h2>Art wires, in suggested order</h2>`);
  html.push(`<p class="cap">Each wire is drawn alone at true size. The black dot is where to start bending; the blue arrow shows the direction; red ticks mark sharp folds. Form the wire against its drawing and check it against the stamped line on the card, then tick the box once it is on the card. Post sizes, where given, are only a suggestion for what to round a curve on.${small ? ` ${small} small loop${small === 1 ? "" : "s"} marked in red: information only, the shape is still yours to keep.` : ""}</p>`);
  for (const w of ordered) html.push(wireRow(w));
  html.push(`<h2>Frame loops</h2>`);
  html.push(`<p class="cap">Wrap round the frame mandrel, then lay the loop on its stamped line. Icons are not to scale. Lengths are the same as the cut list.</p>`);
  frames.forEach(([n, mm], i) => html.push(frameRow(n, mm, i)));
  html.push(`<div class="notes"><h2>Build notes</h2><p class="cap">Write down what happened: the ink and pressure that worked for the stamp, the glue you used and how long it took to go tacky, and any print problems. This is what the next version of the kit is calibrated from.</p>`);
  for (const t2 of ["Ink and stamping pressure that worked:", "Glue (brand, amount) and time until tacky:", "Print problems (stamp, tray, mandrels):", "Anything else:"]) html.push(`<div class="ruled"><span>${esc(t2)}</span></div>`);
  html.push(`<div class="ruled"></div></div>`);
  html.push(`<p class="cap">Wire: flat, ${CARD.wire} mm thick, 1.0 mm tall, on edge. Stamping and placing wires section by section has been bench-tested by the owner; glue brand and amount, curing and filling have not.</p>`);
  html.push(`</body></html>`);
  return html.join("\n");
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/gate.ts
var GATE = {
  groove_w: SCAD_DEFAULTS.groove_w,
  // 0.53 mm
  hard_land_mm: 0.3,
  // ASSUMED: below this the wall between grooves does not print. Blocking.
  warn_land_mm: 0.45,
  // V1 QA "fragile". Warning.
  reliable_land_mm: 0.9,
  // V1 QA "reliable": stats.min_land_mm is reported up to this
  warn_points: 2e3,
  // ASSUMED: fixtures_v2.md: CGAL jig 94 s and ~380 MB at 2490 points, 29 s at 328
  snap_mm: 0.3,
  // a wire end this close to the frame is a butt joint (same 0.3 as scad.ts onWindow)
  junction_ignore_mm: 2,
  // grooves merge where wires meet by design; ignore this far from a junction
  taper_mm: 4,
  // ASSUMED: within this of a joint of either wire, closeness is the joint's taper, not a pinch
  off_tol_mm: 0.05
  // how far outside the window a point may stray before it is reported
};
var mm1 = (v) => v.toFixed(1);
function snapEnd(p, W2, H2) {
  const d2 = [p[0], W2 - p[0], p[1], H2 - p[1]], m = Math.min(...d2);
  if (m > GATE.snap_mm) return p;
  const k = d2.indexOf(m);
  return k === 0 ? [0, p[1]] : k === 1 ? [W2, p[1]] : k === 2 ? [p[0], 0] : [p[0], H2];
}
function toolingGate(design2, state) {
  const [W2, H2] = design2.window_mm, issues = [];
  const wires2 = scadWires(design2, state);
  const points = wires2.length ? patternData(design2, state, "gate").points : 0;
  if (!wires2.length) {
    issues.push({ code: "no_wires", blocking: true, walls: [], message: "There are no wires yet. Draw an outline, or turn some lines into wires, before making tooling." });
    return { ok: false, issues, stats: { wires: 0, points: 0, min_land_mm: 0 } };
  }
  const lines = wires2.map((w, i) => {
    const pts = w.points.map((p) => [p[0], p[1]]);
    if (!w.closed) {
      pts[0] = snapEnd(pts[0], W2, H2);
      pts[pts.length - 1] = snapEnd(pts[pts.length - 1], W2, H2);
    }
    return { id: "w" + String(i).padStart(5, "0"), points: pts };
  });
  const joints = /* @__PURE__ */ new Map();
  const BUTT = SCAD_DEFAULTS.groove_w;
  lines.forEach((l, i) => {
    if (wires2[i].closed) return;
    for (const end of [0, l.points.length - 1]) {
      const e2 = l.points[end], prev = l.points[end === 0 ? Math.min(2, l.points.length - 1) : Math.max(0, l.points.length - 3)];
      const hl = Math.hypot(e2[0] - prev[0], e2[1] - prev[1]) || 1, hx = (e2[0] - prev[0]) / hl, hy = (e2[1] - prev[1]) / hl;
      let best = null, bd = BUTT;
      for (const o of lines) {
        for (let k = 1; k < o.points.length; k++) {
          if (o === l && Math.abs(k - end) < 3) continue;
          const [ax, ay] = o.points[k - 1], [bx, by] = o.points[k], dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
          const t2 = l2 ? Math.max(0, Math.min(1, ((e2[0] - ax) * dx + (e2[1] - ay) * dy) / l2)) : 0;
          const q = [ax + t2 * dx, ay + t2 * dy], d2 = Math.hypot(e2[0] - q[0], e2[1] - q[1]);
          const along = d2 > 1e-9 ? ((q[0] - e2[0]) * hx + (q[1] - e2[1]) * hy) / d2 : 1;
          if (d2 < bd && along > 0.6) {
            bd = d2;
            best = q;
          }
        }
      }
      if (best) {
        l.points[end] = best;
        joints.set(l.id, [...joints.get(l.id) ?? [], best]);
      } else if (e2[0] < 1e-6 || e2[1] < 1e-6 || e2[0] > W2 - 1e-6 || e2[1] > H2 - 1e-6) joints.set(l.id, [...joints.get(l.id) ?? [], e2]);
    }
  });
  const walls = new Map(lines.map((l, i) => [l.id, wires2[i].walls]));
  const FRAME = "~frame";
  const frame = { id: FRAME, points: [[0, 0], [W2, 0], [W2, H2], [0, H2], [0, 0]] };
  const wallsOf = (a2, b2) => [.../* @__PURE__ */ new Set([...walls.get(a2) ?? [], ...walls.get(b2) ?? []])];
  for (const c2 of findCrossings([...lines, frame])) {
    if (c2.a === FRAME || c2.b === FRAME)
      issues.push({ code: "frame_clash", blocking: true, at: c2.at, walls: wallsOf(c2.a, c2.b), message: "A wire runs through the window edge here. Pull it back inside the window, or end it on the edge." });
    else if (c2.a === c2.b)
      issues.push({ code: "crossing", blocking: true, at: c2.at, walls: wallsOf(c2.a, c2.b), message: "A wire crosses itself here. Wire stands on edge and cannot cross: redraw it so it does not." });
    else
      issues.push({ code: "crossing", blocking: true, at: c2.at, walls: wallsOf(c2.a, c2.b), message: "Two wires cross here. Wire stands on edge and cannot cross: remove one, or redraw so they only meet end to end." });
  }
  const horizon = GATE.groove_w + GATE.reliable_land_mm;
  let minLand = GATE.reliable_land_mm;
  for (const p of findPinches([...lines, frame], horizon, GATE.junction_ignore_mm)) {
    if (p.gap_mm < 1e-6) continue;
    const land = p.gap_mm - GATE.groove_w;
    minLand = Math.min(minLand, land);
    if (land >= GATE.warn_land_mm) continue;
    const taper = [p.a, p.b].some((id) => (joints.get(id) ?? []).some((e2) => Math.hypot(e2[0] - p.at[0], e2[1] - p.at[1]) < GATE.taper_mm));
    const blocking = land < GATE.hard_land_mm && !taper, frameHit = p.a === FRAME || p.b === FRAME, w = wallsOf(p.a, p.b);
    const gap = mm1(Math.max(land, 0) + GATE.groove_w);
    if (frameHit)
      issues.push({ code: "frame_clash", blocking, at: p.at, walls: w, message: blocking ? `A wire runs only ${gap} mm from the window edge here without meeting it; the wall between the two grooves (${mm1(Math.max(land, 0))} mm) will not print. Move the wire away from the edge, or extend it so it ends on the edge.` : `A wire runs ${gap} mm from the window edge here; the wall between the grooves is thin (${mm1(land)} mm) and may break. Consider moving it away or ending it on the edge.` });
    else
      issues.push({ code: "groove_too_close", blocking, at: p.at, walls: w, message: blocking ? `Two grooves are only ${gap} mm apart here; the wall between them will not print. Remove one wire or move them apart.` : `Two grooves are ${gap} mm apart here; the wall between them is thin (${mm1(land)} mm) and may break. Consider moving the wires apart.` });
  }
  const out2 = (p) => p[0] < -GATE.off_tol_mm || p[1] < -GATE.off_tol_mm || p[0] > W2 + GATE.off_tol_mm || p[1] > H2 + GATE.off_tol_mm;
  lines.forEach((l) => {
    const bad = l.points.find(out2);
    if (bad && l.points.some((p) => !out2(p)) && !issues.some((i) => i.code === "frame_clash" && i.walls.some((w) => walls.get(l.id).includes(w)) && !i.message.includes("only")))
      issues.push({ code: "frame_clash", blocking: true, at: bad, walls: walls.get(l.id), message: "A wire runs through the window edge here. Pull it back inside the window, or end it on the edge." });
    if (bad) issues.push({ code: "wire_off_card", blocking: false, at: bad, walls: walls.get(l.id), message: "Part of this wire lies outside the window. It will not be part of the tooling grooves; pull it inside the window." });
  });
  if (points > GATE.warn_points)
    issues.push({ code: "too_many_points", blocking: false, walls: [], message: `This pattern has ${points} points. Making the tooling may take several minutes and a lot of memory; simplifying the drawing (fewer, smoother lines) will make it much faster.` });
  return { ok: !issues.some((i) => i.blocking), issues, stats: { wires: wires2.length, points, min_land_mm: Math.round(minLand * 1e3) / 1e3 } };
}

// ../../../../../../../home/user/pokecloisonne_v2/web/src/core/session.ts
function serialize(p) {
  const runs = [];
  let cur = 0, n = 0;
  for (const v of p.ink.data) {
    if ((v ? 1 : 0) === cur) n++;
    else {
      runs.push(n);
      cur ^= 1;
      n = 1;
    }
  }
  runs.push(n);
  return JSON.stringify({ format: p.format, name: p.name, ink: { width: p.ink.width, height: p.ink.height, mm_per_px: p.ink.mm_per_px, runs }, ops: p.ops });
}

// kitrun.ts
var import_fflate = __toESM(require_lib());
var [W, H, ppm, dens] = process.argv.slice(2).map(Number);
var t = (f3) => {
  const a2 = performance.now();
  const r = f3();
  return [r, Math.round(performance.now() - a2)];
};
var ink = rasterise(drawing(W, H, 1, dens), W, H, ppm);
var design = interpretOutline(ink);
var s = replay(design, []);
var out = { W, H, ppm, dens };
{
  let bad = 0, chains = 0;
  const byId = new Map(design.walls.map((w) => [w.id, w]));
  for (const c2 of chainWires(design, s)) {
    chains++;
    try {
      stitch(c2.walls.map((i) => byId.get(i)));
    } catch {
      bad++;
      for (const i of c2.walls) s.overrides.set(i, false);
    }
  }
  out.stitch_failures = bad + "/" + chains;
}
var [rv, a] = t(() => review(design, s));
out.review_ms = a;
var [wires, b] = t(() => kitWires(design, s));
out.kitWires_ms = b;
out.kit_wires = wires.length;
var L = wires.map((w) => w.length_mm).sort((x, y) => x - y);
out.wire_len_mm = { median: Math.round(L[L.length >> 1]), p95: Math.round(L[Math.floor(L.length * 0.95)]), max: Math.round(L[L.length - 1]), total: Math.round(L.reduce((x, y) => x + y, 0)) };
var over = 0;
var tall = 0;
for (const w of wires) {
  const d2 = wireDrawing(w);
  if (d2.width > 56) over++;
  if (d2.height > 270) tall++;
}
out.rows_wider_than_56mm_col = over;
var [sheet, c] = t(() => buildSheet("t", "2026-12-05", wires, design, s));
out.sheet_ms = c;
out.sheet_kb = Math.round(sheet.length / 1024);
out.map_mm_at_3x = [design.window_mm[0] * 3 + 18, design.window_mm[1] * 3 + 18].map(Math.round);
out.row_pages_est = Math.ceil(wires.length / 7);
var [cl, d] = t(() => cutList("t", wires));
out.cutlist_kb = Math.round(cl.length / 1024);
var [rp] = t(() => reportText("t", rv, wires, []));
out.report_kb = Math.round(rp.length / 1024);
var [pd, e] = t(() => patternData(design, s, "t"));
out.patternData_ms = e;
out.scad_points = pd.points;
out.scad_wires = pd.wires.length;
out.pins = pd.pins.length;
var [sc, f2] = t(() => patternDataScad(design, s, "t"));
out.scad_kb = Math.round(sc.length / 1024);
if (process.env.GATE) {
  const [g, tg] = t(() => toolingGate(design, s));
  out.gate_ms = tg;
  out.gate_ok = g.ok;
  out.gate_issues = g.issues.length;
  out.gate_codes = [...new Set(g.issues.map((i) => i.code))];
}
var proj = serialize({ format: "pokecloisonne-project/0.3", name: "t", ink, ops: [] });
var files = { "manufacturing/build_sheet.html": (0, import_fflate.strToU8)(sheet), "manufacturing/cut_list.txt": (0, import_fflate.strToU8)(cl), "manufacturing/report.txt": (0, import_fflate.strToU8)(rp), "manufacturing/pattern_data.scad": (0, import_fflate.strToU8)(sc), "manufacturing/p.json": (0, import_fflate.strToU8)(proj) };
var [zip, g2] = t(() => (0, import_fflate.zipSync)(files, { level: 6 }));
out.zip_kb_without_stl = Math.round(zip.length / 1024);
out.zip_ms = g2;
console.log(JSON.stringify(out));

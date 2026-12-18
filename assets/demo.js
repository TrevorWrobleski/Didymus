/* Didymus: interactive demo.
   The statistics mirror didymus/core.py. All data are simulated. */
(function () {
  "use strict";

  // Outcome probabilities are [pass, missed result, needless message].
  var SCENARIO = [
    { kind: "Research across months of history", n: 12, creditsA: 900, creditsB: 320,
      probsA: [0.90, 0.06, 0.04], probsB: [0.60, 0.38, 0.02] },
    { kind: "Scheduled syncs", n: 14, creditsA: 150, creditsB: 50,
      probsA: [0.60, 0.04, 0.36], probsB: [0.92, 0.06, 0.02] },
    { kind: "Status questions", n: 10, creditsA: 250, creditsB: 90,
      probsA: [0.82, 0.04, 0.14], probsB: [0.80, 0.16, 0.04] },
    { kind: "Stale-instruction cleanup", n: 6, creditsA: 400, creditsB: 140,
      probsA: [0.78, 0.18, 0.04], probsB: [0.60, 0.36, 0.04] }
  ];
  var SHARED = 0.5;
  var MAX_SCALE = 4;
  var THRESHOLD = 0.9;
  var Z_THRESHOLD = 1.2815515655446004;
  var CAP = 150;

  // Random numbers and simulation --------------------------------------------------------

  function mulberry32(seed) {
    return function () {
      seed = (seed + 0x6d2b79f5) | 0;
      var t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function outcome(u, p) {
    if (u < p[0]) return 0;
    if (u < p[0] + p[1]) return 1;
    return 2;
  }

  function simulate(rand, scale) {
    return SCENARIO.map(function (s) {
      var n = s.n * scale, a = new Array(n), b = new Array(n);
      for (var i = 0; i < n; i++) {
        var ua, ub;
        if (rand() < SHARED) { ua = ub = rand(); } else { ua = rand(); ub = rand(); }
        a[i] = outcome(ua, s.probsA);
        b[i] = outcome(ub, s.probsB);
      }
      return { kind: s.kind, creditsA: s.creditsA, creditsB: s.creditsB, n: n, a: a, b: b };
    });
  }

  function prefix(run, scale) {
    return run.map(function (r, k) {
      var n = SCENARIO[k].n * scale;
      return { kind: r.kind, creditsA: r.creditsA, creditsB: r.creditsB, n: n,
               a: r.a.slice(0, n), b: r.b.slice(0, n) };
    });
  }

  // Distributions ------------------------------------------------------------------------

  function erf(x) {
    var sign = x < 0 ? -1 : 1;
    x = Math.abs(x);
    var t = 1 / (1 + 0.3275911 * x);
    var y = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t +
      0.254829592) * t * Math.exp(-x * x);
    return sign * y;
  }

  function normCdf(z) { return 0.5 * (1 + erf(z / Math.SQRT2)); }

  function logGamma(x) {
    var c = [76.18009172947146, -86.50532032941677, 24.01409824083091,
             -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
    var y = x, tmp = x + 5.5;
    tmp -= (x + 0.5) * Math.log(tmp);
    var ser = 1.000000000190015;
    for (var j = 0; j < 6; j++) ser += c[j] / ++y;
    return -tmp + Math.log(2.5066282746310005 * ser / x);
  }

  // Upper regularized incomplete gamma, Q(a, x).
  function gammaQ(a, x) {
    if (x <= 0) return 1;
    var gln = logGamma(a), i, sum, del, ap;
    if (x < a + 1) {
      ap = a; sum = 1 / a; del = sum;
      for (i = 0; i < 200; i++) { ap += 1; del *= x / ap; sum += del; if (Math.abs(del) < Math.abs(sum) * 1e-12) break; }
      return 1 - sum * Math.exp(-x + a * Math.log(x) - gln);
    }
    var b = x + 1 - a, c = 1e300, d = 1 / b, h = d, an;
    for (i = 1; i < 200; i++) {
      an = -i * (i - a); b += 2;
      d = an * d + b; if (Math.abs(d) < 1e-300) d = 1e-300;
      c = b + an / c; if (Math.abs(c) < 1e-300) c = 1e-300;
      d = 1 / d; del = d * c; h *= del;
      if (Math.abs(del - 1) < 1e-12) break;
    }
    return Math.exp(-x + a * Math.log(x) - gln) * h;
  }

  function chi2Sf(q, df) { return gammaQ(df / 2, q / 2); }

  // Statistics (see method.md) -----------------------------------------------------------

  function failureWeight(o, w) { return o === 1 ? 1 : (o === 2 ? w : 0); }

  function pairedDifference(a, b, w) {
    var n = a.length, sx = 0, sxx = 0, passesA = 0, passesB = 0;
    for (var i = 0; i < n; i++) {
      var x = failureWeight(a[i], w) - failureWeight(b[i], w);
      sx += x; sxx += x * x;
      if (a[i] === 0) passesA++;
      if (b[i] === 0) passesB++;
    }
    var nEff = n + 1, mean = sx / nEff;
    var varTask = (sxx + 1) / nEff - mean * mean;
    return { n: n, mean: mean, variance: varTask / nEff, varTask: varTask, passesA: passesA, passesB: passesB };
  }

  function regimeSummary(means, variances) {
    var sw = 0, swm = 0, i;
    for (i = 0; i < means.length; i++) { sw += 1 / variances[i]; swm += means[i] / variances[i]; }
    var mu = swm / sw, q = 0;
    for (i = 0; i < means.length; i++) q += (means[i] - mu) * (means[i] - mu) / variances[i];
    var df = means.length - 1;
    return { q: q, df: df, i2: q > 0 ? Math.max(0, (q - df) / q) : 0, pValue: df > 0 ? chi2Sf(q, df) : 1 };
  }

  function pool(means, variances) {
    var K = means.length, G = 241, tauMax = 2;
    var logPost = new Array(G), condMean = [], condVar = [], g, k;
    for (g = 0; g < G; g++) {
      var tau = tauMax * g / (G - 1), t2 = tau * tau, sw = 0, swm = 0, slogw = 0;
      for (k = 0; k < K; k++) { var wk = 1 / (variances[k] + t2); sw += wk; swm += wk * means[k]; slogw += Math.log(wk); }
      var mu = swm / sw, varMu = 1 / sw, ss = 0;
      for (k = 0; k < K; k++) ss += (means[k] - mu) * (means[k] - mu) / (variances[k] + t2);
      logPost[g] = 0.5 * slogw + 0.5 * Math.log(varMu) - 0.5 * ss;
      var m = new Array(K), v = new Array(K);
      for (k = 0; k < K; k++) {
        var shrink = variances[k] / (variances[k] + t2);
        m[k] = (1 - shrink) * means[k] + shrink * mu;
        v[k] = (1 - shrink) * variances[k] + shrink * shrink * varMu;
      }
      condMean.push(m); condVar.push(v);
    }
    var maxLog = Math.max.apply(null, logPost), total = 0, weights = new Array(G);
    for (g = 0; g < G; g++) { weights[g] = Math.exp(logPost[g] - maxLog); total += weights[g]; }
    var postMean = new Array(K).fill(0), second = new Array(K).fill(0);
    for (g = 0; g < G; g++) {
      weights[g] /= total;
      for (k = 0; k < K; k++) {
        postMean[k] += weights[g] * condMean[g][k];
        second[k] += weights[g] * (condVar[g][k] + condMean[g][k] * condMean[g][k]);
      }
    }
    var postVar = postMean.map(function (mk, i) { return second[i] - mk * mk; });
    var summary = regimeSummary(means, variances);
    return { weights: weights, condMean: condMean, condVar: condVar, postMean: postMean, postVar: postVar,
             q: summary.q, df: summary.df, i2: summary.i2, pValue: summary.pValue };
  }

  function decide(pooled, k, varTask, lam, saved) {
    var mean = pooled.postMean[k], variance = pooled.postVar[k];
    var net = lam * mean + saved, pSwitch;
    if (lam === 0) {
      pSwitch = saved > 0 ? 1 : (saved === 0 ? 0.5 : 0);
    } else {
      pSwitch = 0;
      for (var g = 0; g < pooled.weights.length; g++) {
        var z = (lam * pooled.condMean[g][k] + saved) / (lam * Math.sqrt(pooled.condVar[g][k]));
        pSwitch += pooled.weights[g] * normCdf(z);
      }
    }
    var verdict = pSwitch >= THRESHOLD ? "switch" : (pSwitch <= 1 - THRESHOLD ? "keep" : "open");
    var moreTasks = null, nearBreakEven = false;
    if (verdict === "open") {
      var targetSd = Math.abs(mean + saved / lam) / Z_THRESHOLD;
      var extra = targetSd <= 0 ? Infinity : varTask * (1 / (targetSd * targetSd) - 1 / variance);
      if (extra > CAP) nearBreakEven = true; else moreTasks = Math.max(1, Math.ceil(extra));
    }
    var half = Z_THRESHOLD * lam * Math.sqrt(variance);
    return { pSwitch: pSwitch, verdict: verdict, net: 100 * net, low: 100 * (net - half), high: 100 * (net + half),
             moreTasks: moreTasks, nearBreakEven: nearBreakEven };
  }

  function analyze(run, lam, w) {
    var pairs = run.map(function (r) { return pairedDifference(r.a, r.b, w); });
    var pooled = pool(pairs.map(function (p) { return p.mean; }), pairs.map(function (p) { return p.variance; }));
    var rows = run.map(function (r, k) {
      var d = decide(pooled, k, pairs[k].varTask, lam, r.creditsA - r.creditsB);
      return Object.assign({ kind: r.kind }, pairs[k], d);
    });
    return { rows: rows, pooled: pooled };
  }

  function jointFailPass(passX, passY) {
    return SHARED * Math.max(0, passY - passX) + (1 - SHARED) * (1 - passX) * passY;
  }

  function policyTable(rule, lam, w) {
    var total = SCENARIO.reduce(function (t, s) { return t + s.n; }, 0);
    function summarize(choose) {
      var out = { missed: 0, needless: 0, credits: 0 };
      SCENARIO.forEach(function (s, k) {
        var share = s.n / total, useB = choose(k);
        var p = useB ? s.probsB : s.probsA;
        out.missed += share * p[1];
        out.needless += share * p[2];
        out.credits += share * (useB ? s.creditsB : s.creditsA);
      });
      return out;
    }
    var allA = summarize(function () { return false; });
    var allB = summarize(function () { return true; });
    var ruled = summarize(function (k) { return rule[k]; });
    var span = allB.credits - allA.credits;
    var q = span === 0 ? 0 : Math.min(1, Math.max(0, (ruled.credits - allA.credits) / span));
    var mix = { missed: (1 - q) * allA.missed + q * allB.missed,
                needless: (1 - q) * allA.needless + q * allB.needless,
                credits: (1 - q) * allA.credits + q * allB.credits };
    function per100(d) {
      return { missed: 100 * d.missed, needless: 100 * d.needless, credits: 100 * d.credits,
               net: 100 * (lam * (d.missed + w * d.needless) + d.credits) };
    }
    var fixes = 0, breaks = 0;
    SCENARIO.forEach(function (s, k) {
      if (!rule[k]) return;
      fixes += (s.n / total) * jointFailPass(s.probsA[0], s.probsB[0]);
      breaks += (s.n / total) * jointFailPass(s.probsB[0], s.probsA[0]);
    });
    return { rows: [["Always A (current default)", per100(allA)], ["Always B", per100(allB)],
                    ["Rule from this run", per100(ruled)], ["Random mix with the rule\u2019s budget", per100(mix)]],
             fixes: 100 * fixes, breaks: 100 * breaks };
  }

  var api = { SCENARIO: SCENARIO, mulberry32: mulberry32, simulate: simulate, prefix: prefix,
              pairedDifference: pairedDifference, pool: pool, decide: decide, analyze: analyze,
              policyTable: policyTable, normCdf: normCdf, chi2Sf: chi2Sf };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document === "undefined") return;

  // Interface ----------------------------------------------------------------------------

  var VERDICT_TEXT = { "switch": "Switch to B", keep: "Keep A", open: "Too close to call" };
  var NEEDLESS_TEXT = { 0: "nothing", 0.25: "a quarter of a missed result", 0.5: "half of a missed result",
    0.75: "three quarters of a missed result", 1: "the same as a missed result",
    1.25: "1.25 times a missed result", 1.5: "1.5 times a missed result",
    1.75: "1.75 times a missed result", 2: "twice a missed result" };

  function fmt(x) { return Math.round(x).toLocaleString("en-US"); }
  function listJoin(items) {
    if (items.length <= 2) return items.join(" and ");
    return items.slice(0, -1).join(", ") + ", and " + items[items.length - 1];
  }
  function signed(x) {
    var r = Math.round(x / 100) * 100;
    return (r > 0 ? "+" : r < 0 ? "\u2212" : "") + Math.abs(r).toLocaleString("en-US");
  }
  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (key) {
      if (key === "text") node.textContent = attrs[key];
      else if (key === "class") node.className = attrs[key];
      else node.setAttribute(key, attrs[key]);
    });
    (children || []).forEach(function (c) { if (c) node.appendChild(c); });
    return node;
  }

  function mount(root) {
    var state = { seed: Number(root.getAttribute("data-seed")) || 2027, scale: 1, lam: 3000, w: 0.5,
                  longRun: null, previous: null, reruns: 0 };

    var lamInput = el("input", { type: "range", id: "ks-miss", min: "0", max: "8000", step: "250", value: "3000" });
    var lamOut = el("output", { "for": "ks-miss" });
    var wInput = el("input", { type: "range", id: "ks-needless", min: "0", max: "2", step: "0.25", value: "0.5" });
    var wOut = el("output", { "for": "ks-needless" });
    var sizeSet = el("fieldset", { class: "ks-size" }, [el("legend", { text: "Benchmark size" })]);
    [1, 2, 4].forEach(function (s) {
      var id = "ks-size-" + s;
      var input = el("input", { type: "radio", name: "ks-size", id: id, value: String(s) });
      if (s === 1) input.checked = true;
      sizeSet.appendChild(input);
      sizeSet.appendChild(el("label", { "for": id, text: (42 * s) + " tasks" }));
    });
    var rerun = el("button", { type: "button", class: "ks-rerun", text: "Rerun benchmark" });

    var controls = el("div", { class: "ks-controls" }, [
      el("div", { class: "ks-control" }, [el("label", { "for": "ks-miss", text: "A missed result costs" }), lamInput, lamOut]),
      el("div", { class: "ks-control" }, [el("label", { "for": "ks-needless", text: "A needless message costs" }), wInput, wOut]),
      el("div", { class: "ks-control" }, [sizeSet]),
      el("div", { class: "ks-control ks-action" }, [rerun])
    ]);
    var summary = el("p", { class: "ks-summary", "aria-live": "polite" });
    var tableWrap = el("div", { class: "ks-scroll" });
    var changes = el("p", { class: "ks-note" });
    var regime = el("p", { class: "ks-regime" });
    var ruleText = el("p", { class: "ks-rule" });
    var policyWrap = el("div", { class: "ks-scroll" });
    var policyNote = el("p", { class: "ks-note" });
    root.appendChild(controls);
    root.appendChild(summary);
    root.appendChild(tableWrap);
    root.appendChild(changes);
    root.appendChild(regime);
    root.appendChild(el("h3", { class: "ks-subhead", text: "What the rule from this run would do on new tasks" }));
    root.appendChild(ruleText);
    root.appendChild(policyWrap);
    root.appendChild(policyNote);

    function newRun() { state.longRun = simulate(mulberry32(state.seed), MAX_SCALE); }

    function render() {
      lamOut.textContent = fmt(state.lam) + " credits";
      wOut.textContent = NEEDLESS_TEXT[state.w];
      var run = prefix(state.longRun, state.scale);
      var result = analyze(run, state.lam, state.w);
      var rows = result.rows;
      var totalA = 0, totalB = 0, totalN = 0;
      rows.forEach(function (r) { totalA += r.passesA; totalB += r.passesB; totalN += r.n; });
      summary.textContent = "This run: A passed " + totalA + " of " + totalN + " tasks and B passed " + totalB + ".";

      var table = el("table", { class: "ks-table" });
      var head = el("tr", {}, ["Kind of work", "Passes, A / B", "More passes", "Chance that switching to B pays",
        "Net credits per 100 tasks if switched", "Verdict", "Tasks needed to settle"].map(function (t) {
        return el("th", { scope: "col", text: t });
      }));
      table.appendChild(el("thead", {}, [head]));
      var body = el("tbody");
      rows.forEach(function (r) {
        var more = r.passesA > r.passesB ? "A" : (r.passesB > r.passesA ? "B" : "Tie");
        var pct = Math.round(100 * r.pSwitch);
        var bar = el("span", { class: "ks-track", "aria-hidden": "true" }, [
          el("span", { class: "ks-fill", "data-v": r.verdict, style: "width:" + (100 * r.pSwitch).toFixed(1) + "%" }),
          el("span", { class: "ks-mark ks-lo" }), el("span", { class: "ks-mark ks-hi" })
        ]);
        var settle = r.moreTasks ? "about " + r.moreTasks + " more" : (r.nearBreakEven ? "near break-even" : "\u2014");
        body.appendChild(el("tr", {}, [
          el("th", { scope: "row", text: r.kind }),
          el("td", { class: "ks-num", text: r.passesA + " / " + r.passesB + " of " + r.n }),
          el("td", { text: more }),
          el("td", {}, [el("span", { class: "ks-prob" }, [bar, el("span", { class: "ks-num", text: pct + "%" })])]),
          el("td", { class: "ks-num" }, [el("span", { text: signed(r.net) }),
            el("span", { class: "ks-range", text: " (" + signed(r.low) + " to " + signed(r.high) + ")" })]),
          el("td", { class: "ks-verdict", "data-v": r.verdict, text: VERDICT_TEXT[r.verdict] }),
          el("td", { text: settle })
        ]));
      });
      table.appendChild(body);
      tableWrap.replaceChildren(table);

      if (state.previous && state.previous.seed !== state.seed) {
        var naiveChanged = 0, verdictChanged = 0;
        rows.forEach(function (r, k) {
          var prev = state.previous.rows[k];
          var moreNow = Math.sign(r.passesB - r.passesA), morePrev = Math.sign(prev.passesB - prev.passesA);
          if (moreNow !== morePrev) naiveChanged++;
          if (r.verdict !== prev.verdict) verdictChanged++;
        });
        changes.textContent = "Since the previous run, the \u201cmore passes\u201d column changed for " + naiveChanged +
          " of 4 kinds of work, and the verdict changed for " + verdictChanged + ".";
      } else {
        changes.textContent = "Switch above 90%, keep below 10%. Ranges are 80% intervals.";
      }

      var p = result.pooled;
      var pText = p.pValue < 0.01 ? "p < 0.01" : "p = " + p.pValue.toFixed(2);
      regime.textContent = p.i2 >= 0.5 && p.pValue < 0.1
        ? "Does the better model depend on the kind of work? Yes, by this run: " + Math.round(100 * p.i2) +
          "% of the spread between kinds is more than noise would produce (I\u00b2, " + pText + ")."
        : "Does the better model depend on the kind of work? Not clearly, by this run: I\u00b2 = " +
          Math.round(100 * p.i2) + "%, " + pText + ". Kinds are pulled toward the overall result.";

      var rule = rows.map(function (r) { return r.verdict === "switch"; });
      var switched = rows.filter(function (r, k) { return rule[k]; }).map(function (r) { return r.kind.toLowerCase(); });
      ruleText.textContent = switched.length
        ? "Rule: B for " + listJoin(switched) + "; A for everything else, including close calls."
        : "Rule: keep A everywhere. No kind of work has strong enough evidence to switch.";

      var policy = policyTable(rule, state.lam, state.w);
      var best = Math.min.apply(null, policy.rows.map(function (r) { return r[1].net; }));
      var ptable = el("table", { class: "ks-table ks-policy" });
      ptable.appendChild(el("thead", {}, [el("tr", {}, ["Per 100 tasks", "Missed results", "Needless messages",
        "Credits", "Net cost in credits"].map(function (t) { return el("th", { scope: "col", text: t }); }))]));
      var pbody = el("tbody");
      policy.rows.forEach(function (row) {
        var d = row[1];
        pbody.appendChild(el("tr", { class: d.net === best ? "ks-best" : "" }, [
          el("th", { scope: "row", text: row[0] }),
          el("td", { class: "ks-num", text: d.missed.toFixed(1) }),
          el("td", { class: "ks-num", text: d.needless.toFixed(1) }),
          el("td", { class: "ks-num", text: fmt(d.credits) }),
          el("td", { class: "ks-num", text: fmt(d.net) })
        ]));
      });
      ptable.appendChild(pbody);
      policyWrap.replaceChildren(ptable);
      policyNote.textContent = "Expected values, known exactly here because the data are simulated. " +
        "Net cost counts each missed result at " + fmt(state.lam) + " credits and each needless message at " +
        fmt(state.lam * state.w) + ". " + (switched.length
          ? "Compared with always A, the rule fixes about " + policy.fixes.toFixed(1) +
            " failed tasks per 100 and breaks about " + policy.breaks.toFixed(1) + "."
          : "This rule is the current default, so it fixes and breaks nothing.");

      state.previous = { seed: state.seed, rows: rows };
    }

    lamInput.addEventListener("input", function () { state.lam = Number(lamInput.value); render(); });
    wInput.addEventListener("input", function () { state.w = Number(wInput.value); render(); });
    sizeSet.addEventListener("change", function (e) {
      if (e.target && e.target.name === "ks-size") { state.scale = Number(e.target.value); render(); }
    });
    rerun.addEventListener("click", function () { state.seed += 1; state.reruns += 1; newRun(); render(); });

    newRun();
    render();
  }

  function start() {
    var root = document.getElementById("demo");
    if (root) mount(root);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();

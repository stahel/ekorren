// Optional ?profile. GPU results arrive several frames later. Never wait for the GPU.
export function profile(renderer, reflections, passes) {
  const gl = renderer.getContext(), pending = [], stats = {};
  let ext, start;
  function reset() {
    pending.length = 0;
    ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
  }
  reset();
  renderer.domElement.addEventListener('webglcontextrestored', reset);
  function record(name, metric, value) {
    const row = stats[name] ??= {};
    const data = row[metric] ??= [];
    if (data.length === 180) data.shift();
    data.push(value);
  }
  function poll() {
    if (!ext) return;
    const disjoint = gl.getParameter(ext.GPU_DISJOINT_EXT);
    while (pending.length) {
      const {query, name} = pending[0];
      if (!disjoint && !gl.getQueryParameter(query, gl.QUERY_RESULT_AVAILABLE)) break;
      if (!disjoint) record(name, 'gpuMs', gl.getQueryParameter(query, gl.QUERY_RESULT) / 1e6);
      gl.deleteQuery(query);
      pending.shift();
    }
  }
  function measure(object, method, label) {
    const original = object[method];
    object[method] = function (...args) {
      let name = label === 'scene' && renderer.shadowMap.needsUpdate ? 'sceneWithShadows' : label;
      const info = renderer.info.render, calls = info.calls, triangles = info.triangles;
      const query = ext && pending.length < 64 && !gl.isContextLost() && gl.createQuery();
      if (query) gl.beginQuery(ext.TIME_ELAPSED_EXT, query);
      const t = performance.now();
      try { return original.apply(this, args); }
      finally {
        const elapsed = performance.now() - t;
        if (label === 'reflections' && info.calls === calls) name = 'reflectionSelection';
        if (query) { gl.endQuery(ext.TIME_ELAPSED_EXT); pending.push({query, name}); }
        record(name, 'cpuMs', elapsed);
        record(name, 'calls', info.calls - calls);
        record(name, 'triangles', info.triangles - triangles);
      }
    };
  }
  measure(reflections, 'update', 'reflections');
  for (const [label, pass] of Object.entries(passes)) measure(pass, 'render', label);
  return {
    begin(dt) {
      poll();
      start = performance.now();
      if (dt <= .5) record('frame', 'intervalMs', dt * 1000);
    },
    end() { record('frame', 'cpuMs', performance.now() - start); },
    report() {
      const result = {};
      for (const [name, metrics] of Object.entries(stats)) {
        const row = result[name] = {};
        for (const [metric, values] of Object.entries(metrics)) {
          const sorted = values.slice().sort((a, b) => a - b);
          const percentile = p => +sorted[Math.ceil(p * sorted.length) - 1].toFixed(3);
          row[metric] = percentile(.5);
          if (metric.endsWith('Ms')) row[metric + 'P95'] = percentile(.95);
        }
      }
      return result;
    },
  };
}

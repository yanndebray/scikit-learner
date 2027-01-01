const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const test = require('node:test');
const source = fs.readFileSync(require.resolve('../frontend/js/app.js'), 'utf8');

function browser(storage) {
    const events = {};
    const elements = new Map();
    const calls = [];
    const plots = {};
    function element(id) {
        if (!elements.has(id)) elements.set(id, {
            style: {}, classList: { add() {}, remove() {} }, value: '', add() {}, appendChild() {}, addEventListener() {}
        });
        return elements.get(id);
    }
    const context = vm.createContext({
        document: {
            getElementById: element, querySelector: element, querySelectorAll: () => [],
            createElement: element, addEventListener: (name, fn) => events[name] = fn
        },
        localStorage: storage, window: { addEventListener() {} }, setTimeout() {},
        Option: class {}, bootstrap: { Toast: { getOrCreateInstance: () => ({ show() {} }) } },
        Plotly: { newPlot() {}, react: (id, data) => plots[id] = data },
        pyCall: async (name, [id]) => {
            calls.push(name);
            if (name === 'train') return { model_id: id, model_name: id, category: 'Linear',
                metrics: { r2: 1, cv_r2_mean: 1, rmse: 0, mae: 0 } };
            const values = Array.from({ length: 3000 }, (_, i) => i + Number(id));
            return { predictions: values, actual: values, residuals: values.map(() => 0) };
        }
    });
    const run = code => vm.runInContext(code, context);
    run(source);
    events.DOMContentLoaded();
    return { run, calls, plots, element };
}

test('reload restores all trained charts and the selection without calling Python', async () => {
    const storage = Object.create({
        getItem(key) { return this[key] ?? null; },
        setItem(key, value) { this[key] = value; },
        removeItem(key) { delete this[key]; }
    });
    const live = browser(storage);
    live.run(`Object.assign(state, { identity: 'csv:abc', taskType: 'regression',
        selectedFeatures: ['x'], selectedTarget: 'y', numericColumns: ['x', 'y'], filename: 'a.csv', rows: 3000 })`);
    live.element('cvFolds').value = '5';
    await live.run("trainModels(['1', '2'])");
    await live.run("selectModel('2')");
    const restored = browser(storage);
    assert.equal(restored.run('state.selectedModelId'), '2');
    for (const id of ['1', '2']) {
        await live.run(`selectModel('${id}')`);
        await restored.run(`selectModel('${id}')`);
        const trace = restored.plots.predictedPlot[0];
        assert.deepEqual([...trace.x], [...live.plots.predictedPlot[0].x]);
        assert.deepEqual([...trace.y], [...trace.x]);
        assert.ok(trace.x.length < 3000);
    }
    assert.deepEqual(restored.calls, []);
    assert.equal(restored.element('exportBtn').disabled, true);
    restored.run('clearCachedModels()');
    restored.run("selectModel('1')");
    assert.equal(browser(storage).run('state.selectedModelId'), null);
});

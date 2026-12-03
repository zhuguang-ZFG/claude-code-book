// Deterministic, offline experiments: real async generators and cancellation.
import { pathToFileURL } from 'node:url';

const turn = () => new Promise(resolve => setImmediate(resolve));

function deferred() {
    let resolve;
    const promise = new Promise(done => { resolve = done; });
    return { promise, resolve };
}

export async function pullExperiment() {
    const trace = [];
    let produced = 0;
    let cleaned = false;
    async function* source() {
        try {
            for (const label of ['开始读取', '读到内容', '完成交接']) {
                produced += 1;
                trace.push({ action: 'produce', id: produced });
                yield { id: produced, label };
                trace.push({ action: 'resume', id: produced });
            }
            return { status: 'complete' };
        } finally {
            cleaned = true;
            trace.push({ action: 'cleanup' });
        }
    }
    const iterator = source();
    const beforeFirst = produced;
    const received = [await iterator.next()];
    trace.push({ action: 'display', id: received[0].value.id });
    await turn(); // Give other work a chance without requesting another item.
    const whilePaused = produced;
    received.push(await iterator.next());
    received.push(await iterator.next());
    const terminal = await iterator.next();
    return { beforeFirst, whilePaused, produced, received, terminal, cleaned, trace };
}

export async function bufferExperiment() {
    const trace = [];
    const queue = [];
    const startBackground = deferred();
    let dropped = 0;
    let produced = 1;
    let cleaned = false;
    const background = (async () => {
        await startBackground.promise;
        for (const id of [2, 3, 4]) {
            await turn();
            if (queue.length === 2) {
                const removed = queue.shift();
                dropped += 1;
                trace.push({ action: 'drop_oldest', id: removed });
            }
            queue.push(id);
            produced += 1;
            trace.push({ action: 'background_produce', id, buffered: [...queue] });
        }
    })();
    async function* source() {
        try {
            yield { id: 1 };
            for (const id of queue) yield { id };
        } finally {
            cleaned = true;
        }
    }
    const iterator = source();
    const first = await iterator.next();
    startBackground.resolve();
    await background; // Explicit gate, not an elapsed-time assumption.
    const whilePaused = { displayed: [first.value.id], produced, buffered: [...queue], dropped };
    await iterator.return();
    return { capacity: 2, overflow: 'drop_oldest', whilePaused, cleaned, backgroundJoined: true, trace };
}

function waitForRelease(gate, signal, observe) {
    if (!signal) return gate.promise;
    return new Promise((resolve, reject) => {
        const aborted = () => {
            observe();
            reject(signal.reason);
        };
        if (signal.aborted) {
            aborted();
            return;
        }
        signal.addEventListener('abort', aborted, { once: true });
        gate.promise.then(() => {
            signal.removeEventListener('abort', aborted);
            resolve();
        });
    });
}

export async function cancellationExperiment(mode) {
    if (!['close_only', 'signal_wired', 'signal_ignored'].includes(mode)) {
        throw new Error(`Unknown scenario: ${mode}`);
    }
    const trace = [];
    const gate = deferred();
    const started = deferred();
    const controller = new AbortController();
    const state = { inventory: 5, operationExited: false, cleanup: false,
                    cancellationObserved: false, closeSettled: false };
    async function* source() {
        try {
            state.inventory -= 2;
            trace.push({ action: 'reserve', remaining: state.inventory });
            started.resolve();
            await waitForRelease(gate, mode === 'signal_wired' ? controller.signal : null, () => {
                trace.push({ action: 'abort_listener' });
            });
            state.operationExited = true;
            trace.push({ action: 'operation_complete' });
            yield { kind: 'result', remaining: state.inventory };
            return { status: 'complete' };
        } catch (error) {
            if (error !== controller.signal.reason) throw error;
            state.cancellationObserved = true;
            state.operationExited = true;
            trace.push({ action: 'cancellation_observed' });
            return { status: 'aborted' };
        } finally {
            state.cleanup = true;
            trace.push({ action: 'cleanup' });
        }
    }
    const iterator = source();
    const next = iterator.next();
    await started.promise;
    let closing;
    if (mode === 'close_only') {
        trace.push({ action: 'close_requested' });
        closing = iterator.return({ status: 'closed' }).then(result => {
            state.closeSettled = true;
            return result;
        });
    } else {
        trace.push({ action: 'abort_requested' });
        controller.abort(new Error('Lesson stop request'));
    }
    const immediately = { ...state, signalAborted: controller.signal.aborted };
    await turn();
    const beforeRelease = { ...state, signalAborted: controller.signal.aborted };
    // Release even the deliberately unresponsive operation so no work is left behind.
    trace.push({ action: 'release_gate' });
    gate.resolve();
    const firstResult = await next;
    const closeResult = await (closing ?? iterator.return({ status: 'closed' }));
    state.closeSettled = true;
    return { mode, immediately, beforeRelease, final: { ...state }, firstResult, closeResult, trace };
}

export function answers(data) {
    return data.cancellation.map(row => ({
        scenario: row.mode,
        signal: row.beforeRelease.signalAborted,
        exitedBeforeRelease: row.beforeRelease.operationExited,
        cleanedBeforeRelease: row.beforeRelease.cleanup,
        inventory: row.final.inventory,
    }));
}

export async function runExperiments() {
    const data = { kind: 'executed-offline-async-generator-experiments', runtime: process.version,
                   pull: await pullExperiment(), buffer: await bufferExperiment(), cancellation: [] };
    for (const mode of ['close_only', 'signal_wired', 'signal_ignored']) {
        data.cancellation.push(await cancellationExperiment(mode));
    }
    data.answers = answers(data);
    return data;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
    const data = await runExperiments();
    if (process.argv.includes('--json')) {
        console.log(JSON.stringify(data, null, 2));
    } else {
        console.log('离线教学实验：真实运行生成器与取消信号；没有网络、真实模型或磁盘写入。');
        console.log(`pull: before=${data.pull.beforeFirst} paused=${data.pull.whilePaused} total=${data.pull.produced}`);
        const buffer = data.buffer.whilePaused;
        console.log(`buffer: produced=${buffer.produced} displayed=${buffer.displayed.length} buffered=${buffer.buffered.join(',')} dropped=${buffer.dropped}`);
        for (const row of data.cancellation) {
            console.log(`${row.mode}: signal=${row.beforeRelease.signalAborted} exited=${row.beforeRelease.operationExited} cleaned=${row.beforeRelease.cleanup} stock=${row.final.inventory}`);
        }
        console.log('上述 exited/cleaned 在手动放行等待之前采样；每组结束时均已等待退出与清理。');
        console.log(process.argv.includes('--answers') ? JSON.stringify(data.answers, null, 2)
            : '请填写三组的通知、退出、清理、库存；用 --json 查看完整轨迹，用 --answers 核对。');
    }
}

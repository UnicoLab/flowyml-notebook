import assert from 'node:assert/strict';
import test from 'node:test';
import { createCellEdits } from '../../flowyml_notebook/frontend/src/hooks/cellEdits.js';

test('flushing before run retains edits to different cells and the newest text in each', async () => {
  const sent = [];
  const edits = createCellEdits(async (id, text) => sent.push([id, text]), assert.fail);
  edits.update('load', 'a = 1');
  edits.update('count', 'b = a');
  edits.update('load', 'a = 3');
  await edits.flush();
  assert.deepEqual(sent, [['load', 'a = 3'], ['count', 'b = a']]);
});

test('overlapping flushes wait for the in-flight write and any newer edit', async () => {
  const sent = [];
  let release;
  const edits = createCellEdits(async (_id, text) => {
    sent.push(text);
    if (text === 'old') await new Promise(resolve => { release = resolve; });
  }, assert.fail);
  edits.update('a', 'old');
  const first = edits.flush();
  edits.update('a', 'new');
  const second = edits.flush();
  assert.deepEqual(sent, ['old']);
  release();
  await Promise.all([first, second]);
  assert.deepEqual(sent, ['old', 'new']);
});

test('a failed write blocks execution and can be retried', async () => {
  let attempts = 0;
  const edits = createCellEdits(async () => {
    if (++attempts === 1) throw new Error('offline');
  }, assert.fail);
  edits.update('a', 'new');
  await assert.rejects(edits.flush(), /offline/);
  await edits.flush();
  assert.equal(attempts, 2);
});

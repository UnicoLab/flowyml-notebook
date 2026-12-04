// Coalesce edits to each cell and send one write at a time so an old response
// cannot overwrite a newer graph. Running or saving waits for the same queue.
export function createCellEdits(send, onError, delay = 300) {
  const pending = new Map();
  let active;
  let timer;

  async function drain() {
    while (pending.size) {
      const [id, source] = pending.entries().next().value;
      pending.delete(id);
      try {
        await send(id, source);
      } catch (error) {
        if (!pending.has(id)) pending.set(id, source);
        throw error;
      }
    }
  }

  async function flush() {
    clearTimeout(timer);
    while (active || pending.size) {
      if (!active) active = drain().finally(() => { active = undefined; });
      await active;
    }
  }

  return {
    update(id, source) {
      pending.set(id, source);
      clearTimeout(timer);
      timer = setTimeout(() => flush().catch(onError), delay);
    },
    flush,
  };
}

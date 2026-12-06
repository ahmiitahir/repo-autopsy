// Layers: index.ts -> app.ts (HTTP routes) -> store.ts (in-memory data)
export interface Item {
  id: number;
  name: string;
}

export class ItemStore {
  private items: Item[] = [];
  private nextId = 1;

  create(name: string): Item {
    const item = { id: this.nextId++, name };
    this.items.push(item);
    return item;
  }

  list(limit: number, offset: number): Item[] {
    return this.items.slice(offset, offset + limit);
  }
}

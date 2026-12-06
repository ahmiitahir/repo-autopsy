import { Stage } from "../types";

/** A typed, chainable sequence of stages. */
export class Pipeline<I, O> {
  private constructor(private readonly run: Stage<I, O>) {}

  static start<T>(): Pipeline<T, T> {
    return new Pipeline<T, T>((x) => x);
  }

  pipe<N>(stage: Stage<O, N>): Pipeline<I, N> {
    return new Pipeline<I, N>((x) => stage(this.run(x)));
  }

  execute(input: I): O {
    return this.run(input);
  }
}

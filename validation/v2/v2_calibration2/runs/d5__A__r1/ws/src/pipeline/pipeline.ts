import { Stage } from './stage';

/** Type-safe chain of stages; each `then` returns a new pipeline. */
export class Pipeline<I, O> {
  private constructor(private readonly stages: ReadonlyArray<Stage<any, any>>) {}

  static start<T>(): Pipeline<T, T> {
    return new Pipeline<T, T>([]);
  }

  then<N>(stage: Stage<O, N>): Pipeline<I, N> {
    return new Pipeline<I, N>([...this.stages, stage]);
  }

  get stageNames(): string[] {
    return this.stages.map((s) => s.name);
  }

  run(input: I): O {
    return this.stages.reduce((value, stage) => stage.run(value), input as unknown) as O;
  }
}

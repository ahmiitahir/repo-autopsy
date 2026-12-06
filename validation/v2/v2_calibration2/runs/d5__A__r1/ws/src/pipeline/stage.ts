/** A named, pure transformation from one representation to the next. */
export interface Stage<I, O> {
  readonly name: string;
  run(input: I): O;
}

/- Supplementary fresh-environment replay using the pinned core API. -/
import Lean
import Lean.Replay
open Lean
unsafe def main (args : List String) : IO UInt32 := do
  initSearchPath (← findSysroot)
  let [arg] := args | throw <| IO.userError "usage: Fresh.lean Module"
  let module := arg.toName
  Lean.withImportModules #[{module}] {} fun env => do
    IO.println s!"fresh replay of {module}: {env.constants.map₁.size} constants"
    discard <| Lean.Environment.replay env.constants.map₁ (← mkEmptyEnvironment)
  IO.println s!"PASS fresh {module}"
  return 0

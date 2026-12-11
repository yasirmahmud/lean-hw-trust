import Lean
open Lean
unsafe def main (args : List String) : IO UInt32 := do
  for arg in args do
    let (md, _) ← readModuleData arg
    IO.println <| arg ++ "\t" ++ String.intercalate "," (md.imports.toList.map fun i => i.module.toString)
  return 0

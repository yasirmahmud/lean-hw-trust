/- Kernel replay adapter for toolchains predating leanchecker.
   Mirrors leanchecker replayFromImports: read all olean parts, import only
   dependencies, and submit the target's stored constants to core replay.
   No source elaboration, native evaluation, or skipKernelTC option is used. -/
import Lean
import Lean.Replay

open Lean

unsafe def main (args : List String) : IO UInt32 := do
  initSearchPath (← findSysroot)
  let [arg] := args | throw <| IO.userError "usage: Replay.lean Module"
  let module := arg.toName
  let mFile ← findOLean module
  let mut fnames := #[mFile]
  let sFile := OLeanLevel.server.adjustFileName mFile
  if ← sFile.pathExists then
    fnames := fnames.push sFile
    let pFile := OLeanLevel.private.adjustFileName mFile
    if ← pFile.pathExists then fnames := fnames.push pFile
  let parts ← readModuleDataParts fnames
  if h : parts.size = 0 then throw <| IO.userError "empty module data" else
  let mod := parts[0].1
  let (_, s) ← importModulesCore mod.imports |>.run
  let env ← finalizeImport s mod.imports {} 0 false false (isModule := true)
  let mut constants := {}
  for name in parts[parts.size - 1].1.constNames,
      ci in parts[parts.size - 1].1.constants do
    constants := constants.insert name ci
  IO.println s!"replaying {module}: {constants.size} stored constants"
  discard <| Lean.Environment.replay constants env
  IO.println s!"PASS {module}"
  return 0

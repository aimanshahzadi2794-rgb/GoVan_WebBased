import path from 'node:path';
import { finalizePresentation } from 'file:///C:/Users/Hanan/.codex/plugins/cache/openai-primary-runtime/presentations/26.1203.11240/skills/presentations/container_tools/artifact_tool_utils.mjs';

const workspaceDir=path.resolve('.');
const reference='C:/Users/Hanan/Desktop/FYP FALL 2026/working/GoVan_FYP.pptx';
const result=await finalizePresentation({
  workspaceDir,
  candidatePath:path.resolve('.presentation-build/GoVan_Defence_Themed_Candidate.pptx'),
  finalPath:path.resolve('output/GoVan_Defence_Themed.pptx'),
  pythonExecutable:'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe',
  integrityValidatorPath:'C:/Users/Hanan/.codex/plugins/cache/openai-primary-runtime/presentations/26.1203.11240/skills/presentations/container_tools/inspect_presentation_package_integrity.py',
  layoutValidatorPath:'C:/Users/Hanan/.codex/plugins/cache/openai-primary-runtime/presentations/26.1203.11240/skills/presentations/container_tools/inspect_presentation_layout_geometry.py',
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--cover-role','cover'],
  requestedContentSlideCount:21,
  requiredNativeTableOwnerSlides:[],
  requiredNativeChartOwnerSlides:[],
  fontPolicy:{basis:'reference',families:['Arial','Georgia'],referencePath:reference,referenceSha256:'29030f893ebb83c2ffb7db80969f5773dbff65b5673c867571906f7e06e32738'},
  verifyArtifactToolImport:true,
  receiptPath:path.resolve('.presentation-build/GoVan_Defence_Themed.validation.json'),
});
console.log(JSON.stringify(result));

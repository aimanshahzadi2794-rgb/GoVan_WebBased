import path from 'node:path';
import { finalizePresentation } from 'file:///C:/Users/Hanan/.codex/plugins/cache/openai-primary-runtime/presentations/26.1203.11240/skills/presentations/container_tools/artifact_tool_utils.mjs';

const workspaceDir = path.resolve('.');
const templatePath = 'C:/Users/Hanan/AppData/Local/Packages/5319275A.WhatsAppDesktop_cv1g1gvanyjgm/LocalState/sessions/571DA850E06192C839A924FFEF076BC5ACA18566/transfers/2026-49/Template-06 - Project (Part-1) Defence Presentation(2).pptx';
const result = await finalizePresentation({
  workspaceDir,
  candidatePath: path.resolve('.presentation-build/candidate.pptx'),
  finalPath: path.resolve('output/GoVan_Defence_Template.pptx'),
  pythonExecutable: 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe',
  integrityValidatorPath: 'C:/Users/Hanan/.codex/plugins/cache/openai-primary-runtime/presentations/26.1203.11240/skills/presentations/container_tools/inspect_presentation_package_integrity.py',
  layoutValidatorPath: 'C:/Users/Hanan/.codex/plugins/cache/openai-primary-runtime/presentations/26.1203.11240/skills/presentations/container_tools/inspect_presentation_layout_geometry.py',
  layoutArgs: ['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--cover-role','cover'],
  requestedSlideCount: 22,
  approvedFixedTemplateSlideCount: 22,
  sourceTemplatePath: templatePath,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
  fontPolicy: {basis:'reference',families:['Segoe UI','Segoe UI Light'],referencePath:templatePath,referenceSha256:'ff405f49c5c40cae1703110fa815165c12b34b0923d9e3eea309e0aee20a58c0'},
  verifyArtifactToolImport: true,
  receiptPath: path.resolve('.presentation-build/GoVan_Defence_Template.validation.json'),
});
console.log(JSON.stringify(result));

const { spawnSync } = require("node:child_process");
const { existsSync, mkdtempSync } = require("node:fs");
const path = require("node:path");

try {
  const workspace = process.env.PIPELINE_WORKSPACE;
  const temp = process.env.AGENT_TEMPDIRECTORY;
  if (!workspace || !temp) {
    throw new Error("Pipeline.Workspace and Agent.TempDirectory are required.");
  }

  const report = path.join(mkdtempSync(path.join(temp, "release-verification-")), "report.json");
  const result = spawnSync("python3", [path.join(__dirname, "verify.py")], {
    env: {
      ...process.env,
      VERIFY_WORKSPACE: workspace,
      VERIFY_REPORT: report,
      ARTIFACT: process.env.INPUT_ARTIFACT,
      BUNDLE: process.env.INPUT_BUNDLE,
      SOURCE_REPOSITORY: process.env.INPUT_SOURCEREPOSITORY,
      SIGNER_WORKFLOW: process.env.INPUT_SIGNERWORKFLOW,
      SOURCE_REF: process.env.INPUT_SOURCEREF,
      SOURCE_COMMIT: process.env.INPUT_SOURCECOMMIT,
    },
    stdio: "inherit",
  });

  if (existsSync(report)) {
    const escaped = report.replace(/%/g, "%AZP25").replace(/\r/g, "%0D").replace(/\n/g, "%0A");
    console.log(`##vso[task.setvariable variable=report;isOutput=true]${escaped}`);
  }
  if (result.error || result.status !== 0 || !existsSync(report)) {
    throw new Error("Release verification failed. Check the task log and JSON report.");
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

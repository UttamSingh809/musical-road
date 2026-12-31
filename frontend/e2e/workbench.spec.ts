import { existsSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { expect, test } from "@playwright/test";

function writeSineScaleWav(path: string): void {
  const sampleRate = 44100;
  const durationPerNote = 0.5;
  const pitches = [392, 440, 493.88, 523.25];
  const sampleCount = sampleRate * durationPerNote * pitches.length;
  const dataSize = sampleCount * 2;
  const buffer = Buffer.alloc(44 + dataSize);

  buffer.write("RIFF", 0);
  buffer.writeUInt32LE(36 + dataSize, 4);
  buffer.write("WAVE", 8);
  buffer.write("fmt ", 12);
  buffer.writeUInt32LE(16, 16);
  buffer.writeUInt16LE(1, 20);
  buffer.writeUInt16LE(1, 22);
  buffer.writeUInt32LE(sampleRate, 24);
  buffer.writeUInt32LE(sampleRate * 2, 28);
  buffer.writeUInt16LE(2, 32);
  buffer.writeUInt16LE(16, 34);
  buffer.write("data", 36);
  buffer.writeUInt32LE(dataSize, 40);

  for (let index = 0; index < sampleCount; index += 1) {
    const noteIndex = Math.floor(index / (sampleRate * durationPerNote));
    const noteStart = noteIndex * sampleRate * durationPerNote;
    const time = (index - noteStart) / sampleRate;
    const envelope = Math.min(1, time / 0.015, (durationPerNote - time) / 0.015);
    const sample = Math.sin(2 * Math.PI * pitches[noteIndex] * time) * 0.35 * Math.max(0, envelope);
    buffer.writeInt16LE(Math.round(sample * 32767), 44 + index * 2);
  }

  writeFileSync(path, buffer);
}

test("safety banner and numeric input defaults are valid", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Theoretical proposal only — not a construction specification.", { exact: true }).first()).toBeVisible();

  for (const name of ["Hop length", "Min note duration (s)"]) {
    const input = page.getByLabel(name);
    await expect(input).toBeVisible();
    expect(await input.evaluate((element: HTMLInputElement) => element.checkValidity())).toBe(true);
  }

  await page.getByRole("tab", { name: "Manual Melody" }).click();
  await page.getByRole("button", { name: "Load G4-A4-B4-C5 Test Scale" }).click();

  for (const name of ["Speed (km/h)", "Groove width (mm)", "Groove depth (mm)"]) {
    const input = page.getByLabel(name);
    await expect(input).toBeVisible();
    expect(await input.evaluate((element: HTMLInputElement) => element.checkValidity())).toBe(true);
  }
});

test("audio transcribe renders candidate and blocks compile before confirmation", async ({ page }) => {
  const wavPath = join(tmpdir(), `musical-road-e2e-${Date.now()}.wav`);
  writeSineScaleWav(wavPath);
  try {
    await page.goto("/");
    await page.getByLabel("Audio file").setInputFiles(wavPath);
    await page.getByRole("button", { name: "Transcribe Audio" }).click();
    await expect(page.getByText("UNCONFIRMED CANDIDATE", { exact: true }).first()).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText("Candidate notes", { exact: true })).toBeVisible();
    await expect(page.locator("audio")).toBeVisible();
    const playCandidate = page.getByRole("button", { name: "Play Candidate Melody" });
    await expect(playCandidate).toBeVisible();
    await playCandidate.click();
    await expect(page.getByRole("button", { name: "Stop", exact: true })).toBeVisible();
    await expect(page.getByRole("button", { name: "Play Candidate Melody" })).toBeVisible({
      timeout: 10_000,
    });
    await expect(
      page.getByText(
        "Confirm the melody in Stage 2 (or switch to Manual Melody) to unlock compilation.",
        { exact: false },
      ).first(),
    ).toBeVisible();
  } finally {
    if (existsSync(wavPath)) rmSync(wavPath);
  }
});

test("confirm compile reproduce and keep DXF blocked without acknowledgment", async ({ page }) => {
  const wavPath = join(tmpdir(), `musical-road-e2e-confirm-${Date.now()}.wav`);
  writeSineScaleWav(wavPath);
  try {
    await page.goto("/");
    await page.getByLabel("Audio file").setInputFiles(wavPath);
    await page.getByRole("button", { name: "Transcribe Audio" }).click();
    await expect(page.getByText("UNCONFIRMED CANDIDATE", { exact: true }).first()).toBeVisible({ timeout: 30_000 });

    await page.getByLabel("Reviewer name").fill("E2E Reviewer");
    await page.getByLabel("Review summary").fill("Reviewed the synthetic scale candidate.");
    await page.getByRole("button", { name: "Confirm Candidate Melody" }).click();
    await expect(page.getByText("CONFIRMED", { exact: true }).first()).toBeVisible();
    await expect(page.getByText("candidate_hash", { exact: true })).toBeVisible();

    await page.getByRole("button", { name: "Compile Proposal" }).click();
    await expect(page.getByText("PROPOSAL COMPILED", { exact: true })).toBeVisible({ timeout: 30_000 });
    await expect(page.getByText("Proposal preview", { exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: "project.json" })).toBeVisible();
    await expect(page.getByRole("link", { name: "grooves.csv" })).toBeVisible();
    const playCompiled = page.getByRole("button", { name: "Play Compiled Pitches" });
    await expect(playCompiled).toBeEnabled();
    await expect(page.getByText("No groove pitches are available for playback.")).toHaveCount(0);

    await page.getByRole("button", { name: "Verify Reproducibility" }).click();
    await expect(page.getByText("MATCHED", { exact: true }).first()).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole("button", { name: "Export Proposal DXF" })).toBeDisabled();
  } finally {
    if (existsSync(wavPath)) rmSync(wavPath);
  }
});

test("manual melody mode compiles and reproduces", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("tab", { name: "Manual Melody" }).click();
  await expect(page.getByTestId("step-status-2")).toHaveText("Skipped (manual)");
  await page.getByRole("button", { name: "Load G4-A4-B4-C5 Test Scale" }).click();
  await expect(page.getByLabel("Pitch Hz row 1")).toHaveValue("392");

  await page.getByRole("button", { name: "Compile Proposal" }).click();
  await expect(page.getByText("PROPOSAL COMPILED", { exact: true })).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Proposal preview", { exact: true })).toBeVisible();
  const preview = page.locator(".preview-canvas");
  const zoomFive = page.getByRole("button", { name: "Zoom 5×" });
  await zoomFive.click();
  await expect(zoomFive).toHaveAttribute("aria-pressed", "true");
  expect(await preview.evaluate((element: HTMLDivElement) => element.scrollWidth))
    .toBeGreaterThan(await preview.evaluate((element: HTMLDivElement) => element.clientWidth));
  await page.getByRole("button", { name: "Zoom 1×" }).click();
  await expect(page.getByText("No groove pitches are available for playback.")).toHaveCount(0);
  const playCompiled = page.getByRole("button", { name: "Play Compiled Pitches" });
  await expect(playCompiled).toBeEnabled();
  await playCompiled.click();
  await expect(page.getByRole("button", { name: "Stop", exact: true })).toBeVisible();
  await expect(page.locator(".preview-playhead-overlay")).toBeVisible();
  await expect(page.getByRole("button", { name: "Play Compiled Pitches" })).toBeEnabled({
    timeout: 10_000,
  });
  await expect(page.locator(".preview-playhead-overlay")).toHaveCount(0);
  await page.getByRole("button", { name: "Verify Reproducibility" }).click();
  await expect(page.getByText("MATCHED", { exact: true }).first()).toBeVisible({ timeout: 30_000 });
});

test("manual melody rest preservation extends the layout and remains playable", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("tab", { name: "Manual Melody" }).click();
  await page.getByRole("button", { name: "Load G4-A4-B4-C5 Test Scale" }).click();
  for (const [index, startTime] of [0, 0.6, 1.2, 1.8].entries()) {
    await page.getByLabel(`Start seconds row ${index + 1}`).fill(String(startTime));
  }

  const compileResponseMatches = (url: string, method: string) =>
    url.endsWith("/api/compile") && method === "POST";
  const packedResponsePromise = page.waitForResponse((response) =>
    compileResponseMatches(response.url(), response.request().method()),
  );
  await page.getByRole("button", { name: "Compile Proposal" }).click();
  const packedResponse = await packedResponsePromise;
  expect(packedResponse.ok()).toBe(true);
  const packed = (await packedResponse.json()) as { total_length_m: number };

  const zoomFive = page.getByRole("button", { name: "Zoom 5×" });
  await zoomFive.click();
  await expect(zoomFive).toHaveAttribute("aria-pressed", "true");
  await page.getByLabel("Preserve musical rests (ungrooved gaps)").check();
  const preservedResponsePromise = page.waitForResponse((response) =>
    compileResponseMatches(response.url(), response.request().method()),
  );
  await page.getByRole("button", { name: "Compile Proposal" }).click();
  const preservedResponse = await preservedResponsePromise;
  expect(preservedResponse.ok()).toBe(true);
  const preserved = (await preservedResponse.json()) as { total_length_m: number };

  expect(preserved.total_length_m - packed.total_length_m).toBeGreaterThan(4);
  await expect(page.getByRole("button", { name: "Zoom 1×" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(page.getByText("Preserved", { exact: true })).toBeVisible();
  await expect(page.getByText("No groove pitches are available for playback.")).toHaveCount(0);
  const playCompiled = page.getByRole("button", { name: "Play Compiled Pitches" });
  await expect(playCompiled).toBeEnabled();
  await playCompiled.click();
  await expect(page.getByRole("button", { name: "Stop", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Play Compiled Pitches" })).toBeEnabled({
    timeout: 10_000,
  });

  await page.getByRole("button", { name: "Verify Reproducibility" }).click();
  await expect(page.getByText("MATCHED", { exact: true }).first()).toBeVisible({ timeout: 30_000 });
});

test("manual advisor transposes pitches and drift playback returns to play state", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("tab", { name: "Manual Melody" }).click();
  await page.getByRole("button", { name: "Load G4-A4-B4-C5 Test Scale" }).click();

  const advisor = page.getByRole("region", { name: "Feasibility Advisor" });
  await expect(advisor.getByText("FEASIBLE", { exact: true })).toBeVisible({ timeout: 10_000 });
  const firstPitch = page.getByLabel("Pitch Hz row 1");
  await firstPitch.fill("1200");
  const applyTranspose = advisor.getByRole("button", { name: /Apply Suggested Transpose/ });
  await expect(applyTranspose).toBeVisible({ timeout: 10_000 });
  await applyTranspose.click();
  await expect(firstPitch).not.toHaveValue("1200");
  await expect(advisor.getByText("FEASIBLE", { exact: true })).toBeVisible({ timeout: 10_000 });

  const pitchBeforeSemitone = Number(await firstPitch.inputValue());
  await page.getByRole("button", { name: "Lower row 1 by one semitone" }).click();
  const pitchAfterSemitone = Number(await firstPitch.inputValue());
  expect(pitchAfterSemitone).toBeCloseTo(pitchBeforeSemitone * 2 ** (-1 / 12), 6);
  await expect(advisor.getByText("FEASIBLE", { exact: true })).toBeVisible({ timeout: 10_000 });

  await page.getByRole("button", { name: "Compile Proposal" }).click();
  await expect(page.getByText("PROPOSAL COMPILED", { exact: true })).toBeVisible({ timeout: 30_000 });
  const driftSlider = page.getByLabel("Playback speed drift (%)");
  await driftSlider.evaluate((element) => {
    const slider = element as HTMLInputElement;
    slider.value = "110";
    slider.dispatchEvent(new Event("input", { bubbles: true }));
    slider.dispatchEvent(new Event("change", { bubbles: true }));
  });
  await expect(driftSlider).toHaveValue("110");
  const playCompiled = page.getByRole("button", { name: "Play Compiled Pitches" });
  await expect(playCompiled).toBeEnabled();
  await playCompiled.click();
  await expect(page.getByRole("button", { name: "Stop", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Play Compiled Pitches" })).toBeEnabled({
    timeout: 10_000,
  });
});

test("transposing a confirmed audio candidate requires a fresh confirmation", async ({ page }) => {
  const wavPath = join(tmpdir(), `musical-road-e2e-transpose-${Date.now()}.wav`);
  writeSineScaleWav(wavPath);
  try {
    await page.goto("/");
    await page.getByLabel("Audio file").setInputFiles(wavPath);
    await page.getByRole("button", { name: "Transcribe Audio" }).click();
    await expect(page.getByText("UNCONFIRMED CANDIDATE", { exact: true }).first()).toBeVisible({
      timeout: 30_000,
    });
    const runDisplay = page.locator(".run-id code");
    const originalRunId = await runDisplay.textContent();

    await page.getByLabel("Reviewer name").fill("E2E Reviewer");
    await page.getByLabel("Review summary").fill("Reviewed before transposition.");
    await page.getByRole("button", { name: "Confirm Candidate Melody" }).click();
    await expect(page.getByText("CONFIRMED", { exact: true }).first()).toBeVisible();

    await page.getByLabel("Speed (km/h)").fill("40");
    const advisor = page.getByRole("region", { name: "Feasibility Advisor" });
    const applyTranspose = advisor.getByRole("button", { name: /Apply Suggested Transpose/ });
    await expect(applyTranspose).toBeVisible({ timeout: 10_000 });
    await applyTranspose.click();

    await expect(runDisplay).not.toHaveText(originalRunId ?? "");
    await expect(page.getByText("AWAITING REVIEW", { exact: true }).first()).toBeVisible();
    await expect(page.getByText("CONFIRMED", { exact: true })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Confirm Candidate Melody" })).toBeEnabled();

    await page.getByRole("button", { name: "Confirm Candidate Melody" }).click();
    await expect(page.getByText("CONFIRMED", { exact: true }).first()).toBeVisible();
    await page.getByRole("button", { name: "Compile Proposal" }).click();
    await expect(page.getByText("PROPOSAL COMPILED", { exact: true })).toBeVisible({
      timeout: 30_000,
    });
  } finally {
    if (existsSync(wavPath)) rmSync(wavPath);
  }
});

test("theme and progress rail track the confirmed compile and matched gates", async ({ page }) => {
  const wavPath = join(tmpdir(), `musical-road-e2e-progress-${Date.now()}.wav`);
  writeSineScaleWav(wavPath);
  try {
    await page.addInitScript(() => window.localStorage.setItem("amr-theme", "light"));
    await page.goto("/");

    const safetyNotice = page.getByText(
      "Theoretical proposal only — not a construction specification.",
      { exact: true },
    ).first();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await expect(safetyNotice).toBeVisible();
    await page.getByRole("button", { name: "Switch to Blueprint Dark" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await expect(safetyNotice).toBeVisible();
    await page.getByRole("button", { name: "Switch to Drafting Light" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await expect(safetyNotice).toBeVisible();

    await page.getByLabel("Audio file").setInputFiles(wavPath);
    await page.getByRole("button", { name: "Transcribe Audio" }).click();
    await expect(page.getByText("UNCONFIRMED CANDIDATE", { exact: true }).first()).toBeVisible({
      timeout: 30_000,
    });
    await page.getByLabel("Reviewer name").fill("Progress E2E Reviewer");
    await page.getByLabel("Review summary").fill("Reviewed the synthetic scale.");
    await page.getByRole("button", { name: "Confirm Candidate Melody" }).click();
    await expect(page.getByTestId("step-status-2")).toHaveText("Confirmed");

    await page.getByRole("button", { name: "Compile Proposal" }).click();
    await expect(page.getByTestId("step-status-3")).toHaveText("Compiled", {
      timeout: 30_000,
    });
    await page.getByRole("button", { name: "Verify Reproducibility" }).click();
    await expect(page.getByTestId("step-status-4")).toHaveText("Matched", {
      timeout: 30_000,
    });
  } finally {
    if (existsSync(wavPath)) rmSync(wavPath);
  }
});

test("manual piano roll labels notes and marks the 30 mm ceiling", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("tab", { name: "Manual Melody" }).click();
  await page.getByRole("button", { name: "Load G4-A4-B4-C5 Test Scale" }).click();
  await page.getByLabel("Pitch Hz row 1").fill("659.25");

  const pianoRoll = page.getByRole("img", {
    name: "Melody pitch over time and 30 mm repetition-distance limit",
  });
  await expect(pianoRoll).toBeVisible();
  await expect(page.getByText("30 mm limit · 556 Hz @ 60 km/h")).toBeVisible();
  await expect(page.getByText("659.3 Hz · E5", { exact: true })).toBeVisible();
  await expect(pianoRoll.locator(".piano-note-bar[data-constraint='violation']")).toHaveCount(1);

  const advisor = page.getByRole("region", { name: "Feasibility Advisor" });
  const applyTranspose = advisor.getByRole("button", { name: /Apply Suggested Transpose/ });
  await expect(applyTranspose).toBeVisible({ timeout: 10_000 });
  await applyTranspose.click();
  await expect(pianoRoll.locator(".piano-note-bar[data-constraint='violation']")).toHaveCount(0);
});

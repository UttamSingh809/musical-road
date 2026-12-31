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
    await expect(page.getByText("Confirm the candidate in Stage 2", { exact: false }).first()).toBeVisible();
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

    await page.getByLabel("Reviewer Name (--as)").fill("E2E Reviewer");
    await page.getByLabel("Review Summary (--note)").fill("Reviewed the synthetic scale candidate.");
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
  await page.getByRole("button", { name: "Load G4-A4-B4-C5 Test Scale" }).click();
  await expect(page.getByLabel("Pitch Hz row 1")).toHaveValue("392");

  await page.getByRole("button", { name: "Compile Proposal" }).click();
  await expect(page.getByText("PROPOSAL COMPILED", { exact: true })).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Proposal preview", { exact: true })).toBeVisible();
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

  await page.getByLabel("Preserve musical rests (ungrooved gaps)").check();
  const preservedResponsePromise = page.waitForResponse((response) =>
    compileResponseMatches(response.url(), response.request().method()),
  );
  await page.getByRole("button", { name: "Compile Proposal" }).click();
  const preservedResponse = await preservedResponsePromise;
  expect(preservedResponse.ok()).toBe(true);
  const preserved = (await preservedResponse.json()) as { total_length_m: number };

  expect(preserved.total_length_m - packed.total_length_m).toBeGreaterThan(4);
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

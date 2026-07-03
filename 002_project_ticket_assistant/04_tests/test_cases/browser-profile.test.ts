import { describe, expect, it } from "vitest";
import { profilePathForRoot, profilePathIsSafe } from "../../02_src/app/automation/browser";

describe("persistent browser profile", () => {
  it("keeps the profile below application userData", () => {
    const root = "C:\\Users\\tester\\AppData\\Roaming\\ticket-app";
    const profile = profilePathForRoot(root);
    expect(profile).toBe(`${root}\\chrome-profile`);
    expect(profilePathIsSafe(root, profile)).toBe(true);
    expect(profilePathIsSafe(root, "C:\\Users\\tester")).toBe(false);
  });
});

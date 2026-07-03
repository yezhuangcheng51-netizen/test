import { describe, expect, it } from "vitest";
import {
  isUnavailableText,
  selectLocalCandidate,
  validateRecognitionCandidate
} from "../../02_src/app/automation/adapters/base";
import type { InteractiveCandidate, PageRecognition } from "../../02_src/app/shared/types";

const candidates: InteractiveCandidate[] = [
  {
    id: "specialized-sold-out",
    kind: "ticket",
    text: "普通票 已售罄",
    role: "button",
    source: "specialized",
    visible: true,
    disabled: false,
    unavailable: true,
    fingerprint: "fp"
  },
  {
    id: "specialized-vip",
    kind: "ticket",
    text: "VIP票",
    role: "button",
    source: "specialized",
    visible: true,
    disabled: false,
    unavailable: false,
    fingerprint: "fp"
  },
  {
    id: "generic-normal",
    kind: "ticket",
    text: "普通票",
    role: "button",
    source: "generic",
    visible: true,
    disabled: false,
    unavailable: false,
    fingerprint: "fp"
  }
];

describe("layered recognition policy", () => {
  it("filters sold-out and unavailable labels", () => {
    expect(isUnavailableText("普通票 已售罄")).toBe(true);
    expect(isUnavailableText("缺货登记")).toBe(true);
    expect(isUnavailableText("普通票")).toBe(false);
  });

  it("preserves configured priority order before selector source preference", () => {
    expect(selectLocalCandidate(candidates, "ticket", ["普通票", "VIP票"])?.id).toBe("generic-normal");
  });

  it("accepts a model candidate only when id, fingerprint, kind and allowlist match", () => {
    const recognition: PageRecognition = {
      stage: "ticket",
      candidateId: "generic-normal",
      confidence: 0.9,
      reason: "普通票",
      takeover: false
    };
    expect(validateRecognitionCandidate(recognition, candidates, {
      fingerprint: "fp",
      expectedKind: "ticket",
      allowedTexts: ["普通票"],
      minimumConfidence: 0.75
    })?.id).toBe("generic-normal");
    expect(validateRecognitionCandidate({ ...recognition, confidence: 0.5 }, candidates, {
      fingerprint: "fp",
      expectedKind: "ticket",
      allowedTexts: ["普通票"],
      minimumConfidence: 0.75
    })).toBeUndefined();
  });
});

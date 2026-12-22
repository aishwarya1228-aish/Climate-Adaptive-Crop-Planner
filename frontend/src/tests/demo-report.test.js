import { describe, expect, it } from "vitest";
import { demoDownload } from "../demo/demoApi.js";

describe("demo advisory report", () => {
  it("downloads a real PDF, not plain text with a .pdf name", async () => {
    const blob = await demoDownload("/reports/100");
    expect(blob.type).toBe("application/pdf");
    const text = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsText(blob);
    });
    expect(text.startsWith("%PDF-1.4")).toBe(true);
    expect(text).toContain("%%EOF");
    expect(text).toContain("DEMO ADVISORY REPORT");
  });
});

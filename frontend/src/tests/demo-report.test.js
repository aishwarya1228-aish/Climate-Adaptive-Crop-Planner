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
    // Formal report format: Times New Roman, 12 pt body, centred capital
    // title/headings, and a border line on all four sides.
    expect(text).toContain("/BaseFont /Times-Roman");
    expect(text).toContain("/BaseFont /Times-Bold");
    expect(text).toContain("/F1 12 Tf");
    expect(text).toContain("(AGROCLIMATE INTELLIGENCE) Tj");
    expect(text).toContain("(TOP DEMO CROP RECOMMENDATIONS) Tj");
    expect(text).toContain("36 36 523 770 re");
  });
});

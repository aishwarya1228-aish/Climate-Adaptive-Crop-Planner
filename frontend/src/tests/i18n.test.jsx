import { act, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { LanguageProvider, useI18n } from "../i18n/index.jsx";

function Probe() {
  const { t, lang, setLang } = useI18n();
  return (
    <div>
      <span data-testid="title">{t("nav.dashboard")}</span>
      <span data-testid="lang">{lang}</span>
      <button type="button" onClick={() => setLang("ta")}>switch</button>
      <p className="ta">{t("soil.title")}</p>
    </div>
  );
}

describe("language switching", () => {
  it("defaults to English and switches to Tamil persistently", () => {
    localStorage.clear();
    render(
      <LanguageProvider>
        <Probe />
      </LanguageProvider>
    );
    expect(screen.getByTestId("title")).toHaveTextContent("Dashboard");
    expect(screen.getByText(/Soil Intelligence/i)).toBeInTheDocument();

    act(() => screen.getByRole("button", { name: "switch" }).click());
    expect(screen.getByTestId("lang")).toHaveTextContent("ta");
    expect(screen.getByTestId("title")).toHaveTextContent("மையம்");
    expect(localStorage.getItem("aci.language")).toBe("ta");
  });

  it("falls back to the key when a translation is missing", () => {
    localStorage.setItem("aci.language", "en");
    function Missing() {
      const { t } = useI18n();
      return <span data-testid="missing">{t("nonexistent.key")}</span>;
    }
    render(<LanguageProvider><Missing /></LanguageProvider>);
    expect(screen.getByTestId("missing")).toHaveTextContent("nonexistent.key");
  });
});

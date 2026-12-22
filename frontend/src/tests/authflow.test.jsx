import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { BrowserRouter } from "react-router-dom";
import { AuthProvider } from "../auth/AuthContext.jsx";
import AuthPage from "../pages/AuthPage.jsx";
import { LanguageProvider } from "../i18n/index.jsx";
import { tokenStore } from "../api/client.js";

function renderAuth() {
  return render(
    <LanguageProvider>
      <AuthProvider>
        <BrowserRouter>
          <AuthPage />
        </BrowserRouter>
      </AuthProvider>
    </LanguageProvider>
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe("authentication page", () => {
  it("renders localized form labels and submit control", () => {
    renderAuth();
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /sign in/i })).toBeEnabled();
    expect(screen.getByRole("button", { name: /create an account/i })).toBeEnabled();
  });

  it("submits login and stores tokens from the API response", async () => {
    const fetchMock = vi.fn(async (url) => ({
      ok: true,
      status: 200,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({
        access_token: "acc-token", refresh_token: "ref-token",
        token_type: "bearer", role: "farmer", full_name: "Farmer One",
      }),
    }));
    vi.stubGlobal("fetch", fetchMock);

    renderAuth();
    fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "farmer@example.com" } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: "Password123" } });
    await act(async () => {
      screen.getByRole("button", { name: /sign in/i }).click();
    });
    await waitFor(() => expect(tokenStore.access).toBe("acc-token"));
    expect(tokenStore.refresh).toBe("ref-token");
    expect(fetchMock).toHaveBeenCalled();
  });
});

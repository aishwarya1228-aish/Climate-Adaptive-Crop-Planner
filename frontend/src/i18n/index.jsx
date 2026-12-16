import { createContext, useContext, useEffect, useMemo, useState } from "react";
import en from "./en.json";
import ta from "./ta.json";

const DICTIONARIES = { en, ta };
const LanguageContext = createContext(null);

const LANG_KEY = "aci.language";

export function LanguageProvider({ children }) {
  const [lang, setLang] = useState(() => localStorage.getItem(LANG_KEY) || "en");

  useEffect(() => {
    localStorage.setItem(LANG_KEY, lang);
    document.documentElement.lang = lang;
  }, [lang]);

  const value = useMemo(() => ({
    lang,
    setLang,
    t: (key) => (DICTIONARIES[lang] && DICTIONARIES[lang][key]) || en[key] || key,
    isTamil: lang === "ta",
  }), [lang]);

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useI18n() {
  const ctx = useContext(LanguageContext);
  if (!ctx) throw new Error("useI18n must be used within LanguageProvider");
  return ctx;
}

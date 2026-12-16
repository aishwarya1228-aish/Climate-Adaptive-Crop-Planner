import { useEffect, useState } from "react";
import { api } from "../api/client.js";

export function useDistricts() {
  const [districts, setDistricts] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    api.get("/districts").then((rows) => active && setDistricts(rows)).catch((err) => active && setError(err.message));
    return () => { active = false; };
  }, []);

  return { districts, error };
}

export function useCrops() {
  const [crops, setCrops] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    api.get("/crops").then((rows) => active && setCrops(rows)).catch((err) => active && setError(err.message));
    return () => { active = false; };
  }, []);

  return { crops, error };
}

import { useEffect, useState } from "react";
import { loadPlusConfig, type PlusConfig } from "./plusApi";

const OFF: PlusConfig = { enabled: false, model: "" };

/** 서버 AI+ 설정. 확인 전·404·오류면 enabled=false (기존 화면 유지) */
export function usePlusConfig(): PlusConfig {
  const [config, setConfig] = useState<PlusConfig>(OFF);
  useEffect(() => {
    let alive = true;
    loadPlusConfig().then((c) => { if (alive) setConfig(c); }, () => { if (alive) setConfig(OFF); });
    return () => { alive = false; };
  }, []);
  return config;
}

/** 서버가 AI+를 켰는지 */
export function usePlusEnabled(): boolean {
  return usePlusConfig().enabled;
}

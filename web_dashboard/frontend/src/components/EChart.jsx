import * as echarts from "echarts";
import { useEffect, useRef } from "react";

export function EChart({ option, height = 320, className = "" }) {
  const ref = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!ref.current) return undefined;
    chartRef.current = echarts.init(ref.current, null, { renderer: "canvas" });
    return () => {
      chartRef.current?.dispose();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!chartRef.current) return;
    chartRef.current.setOption(option || {}, true);
  }, [option]);

  useEffect(() => {
    if (!ref.current || !chartRef.current) return undefined;
    const observer = new ResizeObserver(() => chartRef.current?.resize());
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);

  return <div ref={ref} className={className} style={{ height, width: "100%" }} />;
}

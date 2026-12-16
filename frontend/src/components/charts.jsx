import {
  BarElement, CategoryScale, Chart as ChartJS, Legend, LinearScale, LineElement,
  PointElement, Tooltip,
} from "chart.js";
import { Bar, Line } from "react-chartjs-2";

ChartJS.register(CategoryScale, LinearScale, BarElement, LineElement, PointElement, Tooltip, Legend);

const BASE_OPTIONS = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: false } },
  scales: { y: { beginAtZero: true } },
};

export function ForecastTempChart({ dates, maxSeries, minSeries }) {
  return (
    <div className="h-56">
      <Line
        data={{
          labels: dates,
          datasets: [
            { label: "Max °C", data: maxSeries, borderColor: "#244F43", backgroundColor: "#244F43", tension: 0.2 },
            { label: "Min °C", data: minSeries, borderColor: "#A5B9A1", backgroundColor: "#A5B9A1", tension: 0.2 },
          ],
        }}
        options={{ ...BASE_OPTIONS, plugins: { legend: { display: true } } }}
      />
    </div>
  );
}

export function ForecastPrecipChart({ dates, series }) {
  return (
    <div className="h-56">
      <Bar
        data={{ labels: dates, datasets: [{ label: "mm", data: series, backgroundColor: "#777F52" }] }}
        options={BASE_OPTIONS}
      />
    </div>
  );
}

export function MonthlyRainChart({ labels, series }) {
  return (
    <div className="h-64">
      <Bar
        data={{ labels, datasets: [{ label: "mm", data: series, backgroundColor: "#173F35" }] }}
        options={BASE_OPTIONS}
      />
    </div>
  );
}

export function MonthlyTempChart({ labels, series }) {
  return (
    <div className="h-64">
      <Line
        data={{ labels, datasets: [{ label: "°C", data: series, borderColor: "#B69A61", backgroundColor: "#B69A61" }] }}
        options={BASE_OPTIONS}
      />
    </div>
  );
}

export function YearlyRainChart({ labels, series }) {
  return (
    <div className="h-64">
      <Bar
        data={{ labels, datasets: [{ label: "mm", data: series, backgroundColor: "#244F43" }] }}
        options={BASE_OPTIONS}
      />
    </div>
  );
}

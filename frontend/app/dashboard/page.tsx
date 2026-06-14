"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { ArrowLeft } from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Dashboard() {
  const [stats, setStats] = useState<any>(null);
  const [campaigns, setCampaigns] = useState<any[]>([]);

  useEffect(() => {
    fetch(`${API}/api/customers/stats`).then(r => r.json()).then(setStats);
    fetch(`${API}/api/campaigns`).then(r => r.json()).then(setCampaigns);
  }, []);

  const chartData = campaigns.slice(0, 8).map(c => ({
    name: c.name.slice(0, 15),
    sent: c.stats.total,
    delivered: c.stats.delivered,
    opened: c.stats.opened,
    clicked: c.stats.clicked,
  }));

  return (
    <div className="min-h-screen bg-gray-950 text-white p-6">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center gap-3 mb-8">
          <Link href="/" className="text-gray-400 hover:text-white"><ArrowLeft size={20} /></Link>
          <h1 className="text-2xl font-bold">Dashboard</h1>
        </div>

        {stats && (
          <div className="grid grid-cols-3 gap-4 mb-8">
            {[
              { label: "Total Customers", value: stats.total_customers },
              { label: "Total Revenue", value: `₹${stats.total_revenue.toLocaleString('en-IN')}` },
              { label: "Avg Spend", value: `₹${stats.avg_spend.toLocaleString('en-IN')}` },
            ].map(s => (
              <div key={s.label} className="bg-gray-800 rounded-2xl p-5">
                <div className="text-gray-400 text-sm mb-1">{s.label}</div>
                <div className="text-2xl font-bold">{s.value}</div>
              </div>
            ))}
          </div>
        )}

        {campaigns.length > 0 && (
          <div className="bg-gray-800 rounded-2xl p-5 mb-8">
            <h2 className="text-lg font-semibold mb-4">Campaign Performance</h2>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={chartData}>
                <XAxis dataKey="name" tick={{ fill: '#9ca3af', fontSize: 11 }} />
                <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} />
                <Tooltip contentStyle={{ background: '#1f2937', border: 'none', borderRadius: '8px' }} />
                <Bar dataKey="sent" fill="#6d28d9" radius={[4,4,0,0]} name="Sent" />
                <Bar dataKey="delivered" fill="#2563eb" radius={[4,4,0,0]} name="Delivered" />
                <Bar dataKey="opened" fill="#059669" radius={[4,4,0,0]} name="Opened" />
                <Bar dataKey="clicked" fill="#d97706" radius={[4,4,0,0]} name="Clicked" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}

        <div className="bg-gray-800 rounded-2xl p-5">
          <h2 className="text-lg font-semibold mb-4">All Campaigns</h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 text-left border-b border-gray-700">
                <th className="pb-3">Campaign</th>
                <th className="pb-3">Channel</th>
                <th className="pb-3">Sent</th>
                <th className="pb-3">Delivered</th>
                <th className="pb-3">Opened</th>
                <th className="pb-3">Clicked</th>
                <th className="pb-3">Failed</th>
              </tr>
            </thead>
            <tbody>
              {campaigns.map(c => (
                <tr key={c.id} className="border-b border-gray-700/50 hover:bg-gray-700/30">
                  <td className="py-3 font-medium">{c.name}</td>
                  <td className="py-3"><span className="text-xs bg-gray-700 px-2 py-1 rounded-full">{c.channel}</span></td>
                  <td className="py-3">{c.stats.total}</td>
                  <td className="py-3 text-blue-400">{c.stats.delivered}</td>
                  <td className="py-3 text-green-400">{c.stats.opened}</td>
                  <td className="py-3 text-yellow-400">{c.stats.clicked}</td>
                  <td className="py-3 text-red-400">{c.stats.failed}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
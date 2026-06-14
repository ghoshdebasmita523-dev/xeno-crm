"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Customers() {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    fetch(`${API}/api/customers?limit=50`).then(r => r.json()).then(setData);
  }, []);

  return (
    <div className="min-h-screen bg-gray-950 text-white p-6">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center gap-3 mb-8">
          <Link href="/" className="text-gray-400 hover:text-white"><ArrowLeft size={20} /></Link>
          <h1 className="text-2xl font-bold">Customers</h1>
          {data && <span className="text-gray-400 text-sm">({data.total} total)</span>}
        </div>
        <div className="bg-gray-800 rounded-2xl p-5">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 text-left border-b border-gray-700">
                <th className="pb-3">Name</th>
                <th className="pb-3">Email</th>
                <th className="pb-3">City</th>
                <th className="pb-3">Age</th>
                <th className="pb-3">Orders</th>
                <th className="pb-3">Total Spend</th>
              </tr>
            </thead>
            <tbody>
              {data?.customers?.map((c: any) => (
                <tr key={c.id} className="border-b border-gray-700/50 hover:bg-gray-700/30">
                  <td className="py-2.5 font-medium">{c.name}</td>
                  <td className="py-2.5 text-gray-400 text-xs">{c.email}</td>
                  <td className="py-2.5">{c.city}</td>
                  <td className="py-2.5">{c.age}</td>
                  <td className="py-2.5">{c.order_count}</td>
                  <td className="py-2.5 text-green-400">₹{c.total_spend.toLocaleString('en-IN')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
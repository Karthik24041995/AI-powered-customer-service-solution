import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const API_BASE = 'http://localhost:8000/api';

function App() {
  const [metrics, setMetrics] = useState(null);
  const [conversations, setConversations] = useState([]);
  const [edgeCases, setEdgeCases] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  const fetchData = async () => {
    try {
      const [metricsRes, convsRes, edgeRes] = await Promise.all([
        axios.get(`${API_BASE}/monitoring/metrics`),
        axios.get(`${API_BASE}/monitoring/conversations?limit=20`),
        axios.get(`${API_BASE}/monitoring/edge-cases?max_confidence=0.5&limit=10`)
      ]);

      setMetrics(metricsRes.data);
      setConversations(convsRes.data);
      setEdgeCases(edgeRes.data.edge_cases || []);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching data:', error);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-xl text-gray-600">Loading dashboard...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 py-8 px-4">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-3xl font-bold text-gray-900 mb-8">
          AI Customer Service Dashboard
        </h1>

        {/* Metrics Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <MetricCard
            title="Total Conversations"
            value={metrics?.total_conversations || 0}
            color="blue"
          />
          <MetricCard
            title="Active Now"
            value={metrics?.active_conversations || 0}
            color="green"
          />
          <MetricCard
            title="Avg Confidence"
            value={`${((metrics?.avg_confidence || 0) * 100).toFixed(0)}%`}
            color="purple"
          />
          <MetricCard
            title="Handoff Rate"
            value={`${((metrics?.handoff_rate || 0) * 100).toFixed(1)}%`}
            color="orange"
          />
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-lg font-semibold mb-4">Response Time Trend</h2>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={[
                { time: '1h ago', value: 1100 },
                { time: '45m ago', value: 1050 },
                { time: '30m ago', value: 1200 },
                { time: '15m ago', value: 1150 },
                { time: 'Now', value: metrics?.avg_response_time_ms || 1200 }
              ]}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" />
                <YAxis />
                <Tooltip />
                <Line type="monotone" dataKey="value" stroke="#3b82f6" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-lg font-semibold mb-4">Conversations per Hour</h2>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={[
                { hour: '1h', count: 20 },
                { hour: '2h', count: 28 },
                { hour: '3h', count: 25 },
                { hour: 'Now', count: metrics?.conversations_per_hour || 0 }
              ]}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="hour" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="count" fill="#10b981" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Edge Cases Table */}
        <div className="bg-white rounded-lg shadow overflow-hidden mb-8">
          <div className="px-6 py-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold">Edge Cases for Review</h2>
            <p className="text-sm text-gray-600 mt-1">
              Conversations with low confidence scores requiring attention
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Conversation ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Confidence
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Message
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {edgeCases.length === 0 ? (
                  <tr>
                    <td colSpan="4" className="px-6 py-4 text-center text-gray-500">
                      No edge cases found
                    </td>
                  </tr>
                ) : (
                  edgeCases.map((edge, idx) => (
                    <tr key={idx}>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                        {edge.conversation_id?.substring(0, 8)}...
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                          edge.confidence > 0.4 ? 'bg-yellow-100 text-yellow-800' : 'bg-red-100 text-red-800'
                        }`}>
                          {(edge.confidence * 100).toFixed(0)}%
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm text-gray-500">
                        {edge.message?.substring(0, 60)}...
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm">
                        <button className="text-blue-600 hover:text-blue-800 mr-3">
                          Review
                        </button>
                        <button className="text-green-600 hover:text-green-800">
                          Add to KB
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Recent Conversations */}
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold">Recent Conversations</h2>
          </div>
          <div className="divide-y divide-gray-200">
            {conversations.length === 0 ? (
              <div className="px-6 py-4 text-center text-gray-500">
                No conversations yet
              </div>
            ) : (
              conversations.slice(0, 5).map((conv, idx) => (
                <div key={idx} className="px-6 py-4 hover:bg-gray-50">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-sm font-medium text-gray-900">
                        Conversation #{idx + 1}
                      </p>
                      <p className="text-xs text-gray-500 mt-1">
                        {conv.total_turns || 0} turns · Avg confidence: {((conv.avg_confidence || 0) * 100).toFixed(0)}%
                      </p>
                    </div>
                    <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                      conv.handed_off ? 'bg-orange-100 text-orange-800' : 'bg-green-100 text-green-800'
                    }`}>
                      {conv.handed_off ? 'Handed Off' : 'Resolved'}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function MetricCard({ title, value, color }) {
  const colorClasses = {
    blue: 'bg-blue-50 text-blue-700',
    green: 'bg-green-50 text-green-700',
    purple: 'bg-purple-50 text-purple-700',
    orange: 'bg-orange-50 text-orange-700'
  };

  return (
    <div className={`rounded-lg p-6 ${colorClasses[color]}`}>
      <p className="text-sm font-medium opacity-75">{title}</p>
      <p className="text-3xl font-bold mt-2">{value}</p>
    </div>
  );
}

export default App;

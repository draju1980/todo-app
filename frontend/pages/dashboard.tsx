import { useEffect, useState } from 'react';
import { useRouter } from 'next/router';
import axios from 'axios';
import Cookies from 'js-cookie';
import Layout from '../components/Layout';

const API_URL = process.env.BACKEND_URL || 'http://localhost:8000';

interface Workspace {
  id: string;
  name: string;
  slug: string;
}

export default function DashboardPage() {
  const router = useRouter();
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState<any>(null);

  useEffect(() => {
    const token = Cookies.get('token');
    if (!token) {
      router.push('/');
      return;
    }

    fetchWorkspaces();
    fetchUser();
  }, []);

  const fetchUser = async () => {
    try {
      const token = Cookies.get('token');
      const response = await axios.get(`${API_URL}/api/users/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setUser(response.data);
    } catch (err) {
      console.error('Failed to fetch user:', err);
    }
  };

  const fetchWorkspaces = async () => {
    try {
      const token = Cookies.get('token');
      const response = await axios.get(`${API_URL}/api/workspaces`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setWorkspaces(response.data);
    } catch (err) {
      console.error('Failed to fetch workspaces:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    Cookies.remove('token');
    Cookies.remove('user_id');
    router.push('/');
  };

  if (loading) {
    return (
      <Layout>
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </Layout>
    );
  }

  return (
    <Layout
      title="Workspaces"
      onLogout={handleLogout}
      userName={user?.name}
    >
      <div className="space-y-6">
        {workspaces.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-gray-600 mb-4">No workspaces yet</p>
            <button
              onClick={() => router.push('/create-workspace')}
              className="bg-blue-600 hover:bg-blue-700 active:bg-blue-800 text-white px-6 py-3 rounded-lg font-medium transition min-h-touch"
            >
              Create Workspace
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-6">
            {workspaces.map((ws) => (
              <button
                key={ws.id}
                onClick={() => router.push(`/workspace/${ws.id}`)}
                className="bg-white rounded-lg shadow hover:shadow-lg active:shadow-md transition border border-gray-200 p-6 text-left min-h-touch"
              >
                <h3 className="text-lg sm:text-responsive-lg font-semibold text-gray-900 truncate">
                  {ws.name}
                </h3>
                <p className="text-sm text-gray-600 mt-2 truncate">{ws.slug}</p>
                <div className="mt-4 flex items-center justify-between">
                  <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">
                    Workspace
                  </span>
                  <span className="text-blue-600 text-sm font-medium">→</span>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}

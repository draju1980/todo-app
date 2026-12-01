import { useEffect, useState } from 'react';
import { useRouter } from 'next/router';
import axios from 'axios';
import Cookies from 'js-cookie';

const API_URL = process.env.NEXT_PUBLIC_API_URL || '';

interface Task {
  id: string;
  title: string;
  description?: string;
  status: string;
  priority: string;
  assigned_to_id?: string;
}

const statuses = ['todo', 'in_progress', 'in_review', 'done'];
const priorityColors: Record<string, string> = {
  low: 'bg-green-100 text-green-800',
  medium: 'bg-blue-100 text-blue-800',
  high: 'bg-orange-100 text-orange-800',
  urgent: 'bg-red-100 text-red-800',
};

export default function ProjectPage() {
  const router = useRouter();
  const { id: projectId } = router.query;
  const [tasks, setTasks] = useState<Record<string, Task[]>>({
    todo: [],
    in_progress: [],
    in_review: [],
    done: [],
  });
  const [loading, setLoading] = useState(true);
  const [newTaskTitle, setNewTaskTitle] = useState('');

  useEffect(() => {
    if (!projectId) return;

    const token = Cookies.get('token');
    if (!token) {
      router.push('/');
      return;
    }

    fetchTasks();
  }, [projectId]);

  const fetchTasks = async () => {
    try {
      const token = Cookies.get('token');
      const response = await axios.get(`${API_URL}/api/projects/${projectId}/tasks`, {
        headers: { Authorization: `Bearer ${token}` },
      });

      const grouped: Record<string, Task[]> = {
        todo: [],
        in_progress: [],
        in_review: [],
        done: [],
      };

      response.data.forEach((task: Task) => {
        if (grouped[task.status]) {
          grouped[task.status].push(task);
        }
      });

      setTasks(grouped);
    } catch (err) {
      console.error('Failed to fetch tasks:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTaskTitle.trim()) return;

    try {
      const token = Cookies.get('token');
      const response = await axios.post(
        `${API_URL}/api/projects/${projectId}/tasks`,
        {
          title: newTaskTitle,
          description: '',
          status: 'todo',
          priority: 'medium',
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      await fetchTasks();
      setNewTaskTitle('');
    } catch (err) {
      console.error('Failed to create task:', err);
    }
  };

  const handleDeleteTask = async (taskId: string) => {
    try {
      const token = Cookies.get('token');
      await axios.delete(`${API_URL}/api/tasks/${taskId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      await fetchTasks();
    } catch (err) {
      console.error('Failed to delete task:', err);
    }
  };

  const handleUpdateTaskStatus = async (taskId: string, newStatus: string) => {
    try {
      const token = Cookies.get('token');

      // Find the task
      let task = null;
      for (const status of statuses) {
        const found = tasks[status].find((t) => t.id === taskId);
        if (found) {
          task = found;
          break;
        }
      }

      if (!task) return;

      await axios.patch(
        `${API_URL}/api/tasks/${taskId}`,
        { status: newStatus },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      // Update local state
      const oldStatus = task.status;
      setTasks({
        ...tasks,
        [oldStatus]: tasks[oldStatus].filter((t) => t.id !== taskId),
        [newStatus]: [...tasks[newStatus], { ...task, status: newStatus }],
      });
    } catch (err) {
      console.error('Failed to update task:', err);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-full mx-auto px-4 sm:px-6 lg:px-8 py-4 flex justify-between items-center">
          <button
            onClick={() => router.back()}
            className="text-blue-600 hover:text-blue-700 text-sm font-medium"
          >
            ← Back
          </button>
          <h1 className="text-2xl font-bold text-gray-900">Kanban Board</h1>
        </div>
      </header>

      {/* Create Task Form */}
      <div className="bg-white border-b border-gray-200 px-4 sm:px-6 lg:px-8 py-4">
        <form onSubmit={handleCreateTask} className="max-w-md flex gap-2">
          <input
            type="text"
            value={newTaskTitle}
            onChange={(e) => setNewTaskTitle(e.target.value)}
            placeholder="Add a new task..."
            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm"
          />
          <button
            type="submit"
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition"
          >
            Add
          </button>
        </form>
      </div>

      {/* Kanban Board */}
      <main className="p-4 sm:p-6 lg:p-8">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {statuses.map((status) => (
            <div key={status} className="bg-gray-100 rounded-lg p-4">
              <h2 className="font-semibold text-gray-900 mb-4 capitalize">
                {status.replace('_', ' ')} ({tasks[status].length})
              </h2>
              <div className="space-y-3">
                {tasks[status].map((task) => (
                  <div
                    key={task.id}
                    className="bg-white rounded-lg p-4 shadow hover:shadow-md transition border-l-4 border-blue-600 cursor-move"
                  >
                    <h3 className="font-medium text-gray-900 text-sm">{task.title}</h3>
                    {task.description && (
                      <p className="text-xs text-gray-600 mt-1">{task.description}</p>
                    )}
                    <div className="mt-3 flex items-center justify-between gap-2">
                      <span className={`text-xs px-2 py-1 rounded ${priorityColors[task.priority]}`}>
                        {task.priority}
                      </span>
                      <div className="flex items-center gap-2">
                        <select
                          value={status}
                          onChange={(e) => handleUpdateTaskStatus(task.id, e.target.value)}
                          className="text-xs border border-gray-300 rounded px-2 py-1 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        >
                          {statuses.map((s) => (
                            <option key={s} value={s}>
                              {s.replace('_', ' ')}
                            </option>
                          ))}
                        </select>
                        <button
                          type="button"
                          onClick={() => handleDeleteTask(task.id)}
                          className="text-xs text-red-600 hover:text-red-800 font-medium"
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}

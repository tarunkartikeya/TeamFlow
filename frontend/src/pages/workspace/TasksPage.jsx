import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { Plus, ArrowRight, CheckCircle2, MessageSquare } from 'lucide-react';

export default function TasksPage() {
  const [board, setBoard] = useState({ TODO: [], IN_PROGRESS: [], IN_REVIEW: [], DONE: [] });
  const [projects, setProjects] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [formData, setFormData] = useState({ title: '', description: '', project: '', priority: 'MEDIUM' });

  const fetchBoard = () => {
    api.get('/tasks/kanban_board/').then((res) => {
      setBoard(res.data);
    });
  };

  useEffect(() => {
    fetchBoard();
    api.get('/projects/').then((res) => {
      const projs = res.data?.results || res.data || [];
      setProjects(projs);
      if (projs.length > 0) {
        setFormData((prev) => ({ ...prev, project: projs[0].id }));
      }
    });
  }, []);

  const changeStatus = async (taskId, newStatus) => {
    await api.post(`/tasks/${taskId}/change_status/`, { status: newStatus });
    fetchBoard();
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await api.post('/tasks/', formData);
      setShowModal(false);
      setFormData({ title: '', description: '', project: projects[0]?.id || '', priority: 'MEDIUM' });
      fetchBoard();
    } catch (err) {
      alert(err.response?.data?.error || 'Failed to create task');
    }
  };

  const columns = [
    { key: 'TODO', label: 'To Do', color: 'border-gray-700' },
    { key: 'IN_PROGRESS', label: 'In Progress', color: 'border-indigo-500' },
    { key: 'IN_REVIEW', label: 'In Review', color: 'border-amber-500' },
    { key: 'DONE', label: 'Done', color: 'border-emerald-500' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Tasks Kanban Board</h2>
          <p className="text-xs text-gray-400">Interactive task tracking with status transitions</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 rounded-xl text-xs font-semibold text-white shadow-lg shadow-indigo-600/30 transition"
        >
          <Plus className="h-4 w-4" />
          <span>New Task</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 overflow-x-auto min-h-[500px]">
        {columns.map((col) => (
          <div key={col.key} className="bg-gray-900/60 border border-gray-800 rounded-2xl p-4 flex flex-col justify-between">
            <div className="space-y-3">
              <div className={`flex items-center justify-between pb-3 border-b-2 ${col.color}`}>
                <span className="text-xs font-bold text-gray-200 uppercase tracking-wider">{col.label}</span>
                <span className="text-xs px-2 py-0.5 rounded-full bg-gray-800 text-gray-400 font-bold">
                  {board[col.key]?.length || 0}
                </span>
              </div>

              <div className="space-y-3">
                {board[col.key]?.map((task) => (
                  <div key={task.id} className="p-4 rounded-xl bg-gray-950 border border-gray-800 space-y-2 shadow-sm">
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="text-indigo-400 font-semibold">{task.project_name}</span>
                      <span className={`font-bold px-1.5 py-0.5 rounded ${
                        task.priority === 'URGENT' ? 'bg-rose-500/20 text-rose-400' :
                        task.priority === 'HIGH' ? 'bg-amber-500/20 text-amber-400' : 'bg-gray-800 text-gray-400'
                      }`}>
                        {task.priority}
                      </span>
                    </div>

                    <h4 className="text-xs font-bold text-gray-100">{task.title}</h4>
                    {task.description && <p className="text-[11px] text-gray-400 line-clamp-2">{task.description}</p>}

                    {/* Move Status Buttons */}
                    <div className="flex items-center justify-between pt-2 border-t border-gray-800/80 text-[10px]">
                      <span className="text-gray-500">{task.assignee_details?.full_name || 'Unassigned'}</span>
                      <div className="flex items-center gap-1">
                        {col.key !== 'DONE' && (
                          <button
                            onClick={() => {
                              const next = col.key === 'TODO' ? 'IN_PROGRESS' : col.key === 'IN_PROGRESS' ? 'IN_REVIEW' : 'DONE';
                              changeStatus(task.id, next);
                            }}
                            className="px-2 py-0.5 rounded bg-indigo-600/30 hover:bg-indigo-600 text-indigo-200 transition text-[9px] font-bold"
                          >
                            Advance →
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Create Task Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6 w-full max-w-md space-y-4 shadow-2xl">
            <h3 className="text-lg font-bold text-white">Create New Task</h3>
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Project</label>
                <select
                  required
                  value={formData.project}
                  onChange={(e) => setFormData({ ...formData, project: e.target.value })}
                  className="w-full bg-gray-950 border border-gray-800 rounded-xl px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-indigo-500"
                >
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Task Title</label>
                <input
                  type="text"
                  required
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  className="w-full bg-gray-950 border border-gray-800 rounded-xl px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Description</label>
                <textarea
                  rows={3}
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  className="w-full bg-gray-950 border border-gray-800 rounded-xl px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Priority</label>
                <select
                  value={formData.priority}
                  onChange={(e) => setFormData({ ...formData, priority: e.target.value })}
                  className="w-full bg-gray-950 border border-gray-800 rounded-xl px-3 py-2 text-sm text-gray-100 focus:outline-none focus:border-indigo-500"
                >
                  <option value="LOW">Low</option>
                  <option value="MEDIUM">Medium</option>
                  <option value="HIGH">High</option>
                  <option value="URGENT">Urgent</option>
                </select>
              </div>

              <div className="flex items-center justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 text-xs font-medium text-gray-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-semibold"
                >
                  Create Task
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

import { useEffect, useRef, useState } from 'react';
import ReactFlow, {
  Background,
  Controls,
  Edge,
  MiniMap,
  Node,
  Position,
  useEdgesState,
  useNodesState,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { Search, User, X, ChevronRight, Users, DollarSign, Layers } from 'lucide-react';
import { userApi } from '../api/client';
import type { UserGraph, UserNode } from '../types';

interface GraphViewProps {
  userId?: string;
}

interface UserSearchResult {
  id: string;
  username: string;
  email: string;
  reward_balance: number;
  status: string;
}

const nodeColors: Record<string, string> = {
  active: '#22c55e',
  suspended: '#ef4444',
  flagged: '#f59e0b',
};

function buildGraphData(graph: UserGraph): { nodes: Node[]; edges: Edge[] } {
  const nodes: Node[] = [];
  const edges: Edge[] = [];
  const nodeWidth = 180;
  const levelHeight = 120;

  // Add root user
  nodes.push({
    id: graph.user.id,
    type: 'default',
    position: { x: 0, y: 0 },
    data: {
      label: (
        <div className="text-center p-2">
          <div className="font-bold text-sm">{graph.user.username}</div>
          <div className="text-xs opacity-90">${graph.user.reward_balance}</div>
          <div className="text-[10px] uppercase tracking-wider mt-1 opacity-75">{graph.user.status}</div>
        </div>
      ),
    },
    style: {
      background: nodeColors[graph.user.status] || '#3b82f6',
      color: 'white',
      border: '3px solid #1e40af',
      borderRadius: '12px',
      width: nodeWidth,
      boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
    },
    sourcePosition: Position.Bottom,
    targetPosition: Position.Top,
  });

  // Helper to add nodes recursively with better layout
  function addNodesAndEdges(
    parentNode: UserNode | { id: string },
    children: UserNode[],
    level: number,
    parentX: number
  ): void {
    if (!children || children.length === 0) return;

    const spacing = nodeWidth + 40;
    const totalWidth = (children.length - 1) * spacing;
    let currentX = parentX - totalWidth / 2;

    children.forEach((child) => {
      const x = currentX;
      const y = level * levelHeight;

      nodes.push({
        id: child.id,
        type: 'default',
        position: { x, y },
        data: {
          label: (
            <div className="text-center p-2">
              <div className="font-semibold text-sm">{child.username}</div>
              <div className="text-xs opacity-90">${child.reward_balance}</div>
              <div className="text-[10px] uppercase tracking-wider mt-1 opacity-75">{child.status}</div>
            </div>
          ),
        },
        style: {
          background: nodeColors[child.status] || '#3b82f6',
          color: 'white',
          borderRadius: '10px',
          width: nodeWidth,
          boxShadow: '0 2px 4px -1px rgba(0, 0, 0, 0.1)',
        },
        sourcePosition: Position.Bottom,
        targetPosition: Position.Top,
      });

      edges.push({
        id: `${parentNode.id}-${child.id}`,
        source: parentNode.id,
        target: child.id,
        type: 'smoothstep',
        animated: true,
        style: { stroke: '#64748b', strokeWidth: 2 },
      });

      if (child.children && child.children.length > 0) {
        addNodesAndEdges(child, child.children, level + 1, x);
      }

      currentX += spacing;
    });
  }

  if (graph.descendants.length > 0) {
    addNodesAndEdges({ id: graph.user.id }, graph.descendants, 1, 0);
  }

  return { nodes, edges };
}

export function GraphView({ userId }: GraphViewProps) {
  const [graph, setGraph] = useState<UserGraph | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  
  // Search state
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<UserSearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);
  const [selectedUser, setSelectedUser] = useState<UserSearchResult | null>(null);
  const searchRef = useRef<HTMLDivElement>(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (searchRef.current && !searchRef.current.contains(event.target as Node)) {
        setShowDropdown(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Search debounce
  useEffect(() => {
    const timeoutId = setTimeout(() => {
      if (searchQuery.length >= 2) {
        performSearch(searchQuery);
      } else {
        setSearchResults([]);
        setShowDropdown(false);
      }
    }, 300);

    return () => clearTimeout(timeoutId);
  }, [searchQuery]);

  const performSearch = async (query: string) => {
    setIsSearching(true);
    try {
      const response = await userApi.search(query);
      setSearchResults(response.data as UserSearchResult[]);
      setShowDropdown(true);
    } catch (err) {
      console.error('Search failed:', err);
    } finally {
      setIsSearching(false);
    }
  };

  const loadGraph = async (id: string, user?: UserSearchResult) => {
    if (!id) return;
    
    setLoading(true);
    setError(null);
    
    try {
      const response = await userApi.getGraph(id, 4);
      const graphData = response.data as UserGraph;
      setGraph(graphData);
      
      if (user) {
        setSelectedUser(user);
      }
      
      const { nodes: flowNodes, edges: flowEdges } = buildGraphData(graphData);
      setNodes(flowNodes);
      setEdges(flowEdges);
    } catch (err) {
      setError('Failed to load user graph');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectUser = (user: UserSearchResult) => {
    setSearchQuery(user.username);
    setShowDropdown(false);
    setSelectedUser(user);
    loadGraph(user.id, user);
  };

  const clearSearch = () => {
    setSearchQuery('');
    setSearchResults([]);
    setSelectedUser(null);
    setGraph(null);
    setNodes([]);
    setEdges([]);
  };

  useEffect(() => {
    if (userId) {
      loadGraph(userId);
    }
  }, [userId]);

  return (
    <div className="bg-white rounded-xl shadow-lg border border-gray-100">
      {/* Header */}
      <div className="p-6 border-b border-gray-100">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-100 rounded-lg">
              <Users className="w-6 h-6 text-blue-600" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-gray-800">Referral Network</h2>
              <p className="text-sm text-gray-500">Visualize user referral trees</p>
            </div>
          </div>
        </div>
      </div>
      
      <div className="p-6">
        {/* Search Box */}
        <div className="relative mb-6" ref={searchRef}>
          <label className="block text-sm font-semibold text-gray-700 mb-2">
            Search User
          </label>
          <div className="relative">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <Search className="h-5 w-5 text-gray-400" />
            </div>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Type username or email to search..."
              className="block w-full pl-10 pr-10 py-3 border border-gray-300 rounded-lg leading-5 bg-white placeholder-gray-400 focus:outline-none focus:placeholder-gray-300 focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition duration-150 ease-in-out"
            />
            {searchQuery && (
              <button
                onClick={clearSearch}
                className="absolute inset-y-0 right-0 pr-3 flex items-center"
              >
                <X className="h-5 w-5 text-gray-400 hover:text-gray-600" />
              </button>
            )}
            {isSearching && (
              <div className="absolute inset-y-0 right-10 pr-3 flex items-center">
                <div className="animate-spin h-4 w-4 border-2 border-blue-500 border-t-transparent rounded-full"></div>
              </div>
            )}
          </div>

          {/* Search Results Dropdown */}
          {showDropdown && searchResults.length > 0 && (
            <div className="absolute z-50 mt-1 w-full bg-white shadow-lg rounded-lg border border-gray-200 max-h-80 overflow-auto">
              <div className="py-2">
                <div className="px-4 py-2 text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  Search Results ({searchResults.length})
                </div>
                {searchResults.map((user) => (
                  <button
                    key={user.id}
                    onClick={() => handleSelectUser(user)}
                    className="w-full px-4 py-3 hover:bg-blue-50 transition-colors flex items-center justify-between group"
                  >
                    <div className="flex items-center gap-3">
                      <div className={`w-10 h-10 rounded-full flex items-center justify-center text-white font-semibold ${
                        user.status === 'active' ? 'bg-green-500' : 
                        user.status === 'suspended' ? 'bg-red-500' : 'bg-yellow-500'
                      }`}>
                        {user.username.charAt(0).toUpperCase()}
                      </div>
                      <div className="text-left">
                        <div className="font-semibold text-gray-900 group-hover:text-blue-700">
                          {user.username}
                        </div>
                        <div className="text-sm text-gray-500">{user.email}</div>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-sm font-medium text-gray-600">
                        ${user.reward_balance}
                      </span>
                      <ChevronRight className="w-5 h-5 text-gray-400 group-hover:text-blue-500" />
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {showDropdown && searchQuery.length >= 2 && searchResults.length === 0 && !isSearching && (
            <div className="absolute z-50 mt-1 w-full bg-white shadow-lg rounded-lg border border-gray-200">
              <div className="px-4 py-6 text-center text-gray-500">
                <User className="w-12 h-12 mx-auto mb-2 text-gray-300" />
                <p>No users found matching "{searchQuery}"</p>
              </div>
            </div>
          )}
        </div>

        {/* Selected User Info */}
        {selectedUser && (
          <div className="mb-6 p-4 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg border border-blue-100">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className={`w-12 h-12 rounded-full flex items-center justify-center text-white font-bold text-lg ${
                  selectedUser.status === 'active' ? 'bg-green-500' : 
                  selectedUser.status === 'suspended' ? 'bg-red-500' : 'bg-yellow-500'
                }`}>
                  {selectedUser.username.charAt(0).toUpperCase()}
                </div>
                <div>
                  <h3 className="text-lg font-bold text-gray-900">{selectedUser.username}</h3>
                  <p className="text-sm text-gray-600">{selectedUser.email}</p>
                </div>
              </div>
              <div className="flex gap-6">
                <div className="text-center">
                  <div className="flex items-center gap-1 text-sm text-gray-500 mb-1">
                    <DollarSign className="w-4 h-4" />
                    Balance
                  </div>
                  <div className="text-xl font-bold text-green-600">${selectedUser.reward_balance}</div>
                </div>
                <div className="text-center">
                  <div className="flex items-center gap-1 text-sm text-gray-500 mb-1">
                    <Layers className="w-4 h-4" />
                    Status
                  </div>
                  <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                    selectedUser.status === 'active' ? 'bg-green-100 text-green-800' :
                    selectedUser.status === 'suspended' ? 'bg-red-100 text-red-800' :
                    'bg-yellow-100 text-yellow-800'
                  }`}>
                    {selectedUser.status}
                  </span>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-lg flex items-center gap-3">
            <div className="p-1 bg-red-100 rounded-full">
              <X className="w-4 h-4 text-red-600" />
            </div>
            <span className="text-red-700">{error}</span>
          </div>
        )}

        {/* Graph Stats */}
        {graph && (
          <div className="mb-4 grid grid-cols-4 gap-4">
            <div className="p-3 bg-gray-50 rounded-lg text-center">
              <div className="text-2xl font-bold text-gray-800">{graph.total_descendants}</div>
              <div className="text-xs text-gray-500 uppercase tracking-wider">Descendants</div>
            </div>
            <div className="p-3 bg-gray-50 rounded-lg text-center">
              <div className="text-2xl font-bold text-gray-800">{graph.max_depth}</div>
              <div className="text-xs text-gray-500 uppercase tracking-wider">Max Depth</div>
            </div>
            <div className="p-3 bg-gray-50 rounded-lg text-center">
              <div className="text-2xl font-bold text-gray-800">{graph.ancestors.length}</div>
              <div className="text-xs text-gray-500 uppercase tracking-wider">Ancestors</div>
            </div>
            <div className="p-3 bg-gray-50 rounded-lg text-center">
              <div className="text-2xl font-bold text-gray-800">${graph.user.reward_balance}</div>
              <div className="text-xs text-gray-500 uppercase tracking-wider">Rewards</div>
            </div>
          </div>
        )}

        {/* Graph Canvas */}
        <div className="h-[500px] border border-gray-200 rounded-lg bg-gray-50">
          {nodes.length > 0 ? (
            <ReactFlow
              nodes={nodes}
              edges={edges}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              fitView
              fitViewOptions={{ padding: 0.2 }}
              attributionPosition="bottom-right"
              minZoom={0.1}
              maxZoom={2}
            >
              <MiniMap 
                nodeStrokeWidth={3} 
                zoomable 
                pannable 
                className="bg-white border border-gray-200 rounded-lg shadow-md"
              />
              <Controls className="bg-white border border-gray-200 shadow-md" />
              <Background color="#cbd5e1" gap={20} size={1} />
            </ReactFlow>
          ) : (
            <div className="h-full flex flex-col items-center justify-center text-gray-400">
              {loading ? (
                <>
                  <div className="animate-spin h-10 w-10 border-4 border-blue-500 border-t-transparent rounded-full mb-4"></div>
                  <p className="text-lg">Loading graph...</p>
                </>
              ) : (
                <>
                  <Users className="w-16 h-16 mb-4 text-gray-300" />
                  <p className="text-lg">Search for a user to visualize their referral tree</p>
                  <p className="text-sm text-gray-400 mt-2">Type at least 2 characters to search</p>
                </>
              )}
            </div>
          )}
        </div>

        {/* Legend */}
        <div className="mt-4 flex items-center justify-center gap-6 text-sm">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-green-500"></div>
            <span className="text-gray-600">Active</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-yellow-500"></div>
            <span className="text-gray-600">Flagged</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-red-500"></div>
            <span className="text-gray-600">Suspended</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-blue-500"></div>
            <span className="text-gray-600">Root User</span>
          </div>
        </div>
      </div>
    </div>
  );
}

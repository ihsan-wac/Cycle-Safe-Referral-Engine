import { useEffect, useRef, useState } from 'react';
import { UserPlus, Search, CheckCircle, XCircle, AlertTriangle, User, ChevronRight, RefreshCw } from 'lucide-react';
import { userApi, referralApi } from '../api/client';

interface UserSearchResult {
  id: string;
  username: string;
  email: string;
  reward_balance: number;
  status: string;
}

interface TestResult {
  success: boolean;
  message: string;
  status: 'accepted' | 'rejected';
  reason?: string;
  rewards_distributed?: Array<{
    user_id: string;
    username: string;
    amount: number;
    depth: number;
  }>;
}

export function TestReferralPanel() {
  // New user form state
  const [newUsername, setNewUsername] = useState('');
  const [newEmail, setNewEmail] = useState('');
  
  // Referrer search state
  const [referrerQuery, setReferrerQuery] = useState('');
  const [referrerResults, setReferrerResults] = useState<UserSearchResult[]>([]);
  const [selectedReferrer, setSelectedReferrer] = useState<UserSearchResult | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);
  const referrerRef = useRef<HTMLDivElement>(null);
  
  // Submission state
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [testResult, setTestResult] = useState<TestResult | null>(null);
  const [createdUser, setCreatedUser] = useState<UserSearchResult | null>(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (referrerRef.current && !referrerRef.current.contains(event.target as Node)) {
        setShowDropdown(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Search debounce for referrer
  useEffect(() => {
    const timeoutId = setTimeout(() => {
      if (referrerQuery.length >= 2) {
        performSearch(referrerQuery);
      } else {
        setReferrerResults([]);
        setShowDropdown(false);
      }
    }, 300);

    return () => clearTimeout(timeoutId);
  }, [referrerQuery]);

  const performSearch = async (query: string) => {
    setIsSearching(true);
    try {
      const response = await userApi.search(query);
      setReferrerResults(response.data as UserSearchResult[]);
      setShowDropdown(true);
    } catch (err) {
      console.error('Search failed:', err);
    } finally {
      setIsSearching(false);
    }
  };

  const handleSelectReferrer = (user: UserSearchResult) => {
    setReferrerQuery(user.username);
    setSelectedReferrer(user);
    setShowDropdown(false);
  };

  const clearReferrer = () => {
    setReferrerQuery('');
    setSelectedReferrer(null);
    setReferrerResults([]);
  };

  const handleSubmit = async () => {
    if (!newUsername || !newEmail) {
      alert('Please enter username and email for the new user');
      return;
    }

    setIsSubmitting(true);
    setTestResult(null);

    try {
      // Step 1: Create the new user
      const createResponse = await userApi.create({
        username: newUsername,
        email: newEmail,
      });
      
      const newUser = createResponse.data as UserSearchResult;
      setCreatedUser(newUser);

      // Step 2: If referrer selected, claim the referral
      if (selectedReferrer) {
        const claimResponse = await referralApi.claim({
          new_user_id: newUser.id,
          referrer_code: selectedReferrer.username,
        });

        const result = claimResponse.data as TestResult;
        setTestResult(result);
      } else {
        setTestResult({
          success: true,
          status: 'accepted',
          message: 'User created successfully without referrer',
        });
      }

      // Clear form after success
      setNewUsername('');
      setNewEmail('');
      clearReferrer();
    } catch (err: any) {
      console.error('Test referral failed:', err);
      setTestResult({
        success: false,
        status: 'rejected',
        message: err.response?.data?.detail || 'Failed to create user or claim referral',
        reason: err.response?.data?.detail,
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const resetTest = () => {
    setTestResult(null);
    setCreatedUser(null);
    setNewUsername('');
    setNewEmail('');
    clearReferrer();
  };

  const generateRandomUser = () => {
    const randomNum = Math.floor(Math.random() * 10000);
    setNewUsername(`testuser${randomNum}`);
    setNewEmail(`test${randomNum}@example.com`);
  };

  return (
    <div className="bg-white rounded-xl shadow-lg border border-gray-100">
      <div className="p-6 border-b border-gray-100">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-green-100 rounded-lg">
              <UserPlus className="w-6 h-6 text-green-600" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-gray-800">Test Referral System</h2>
              <p className="text-sm text-gray-500">Create users and test referrals easily</p>
            </div>
          </div>
          <button
            onClick={generateRandomUser}
            className="flex items-center gap-2 px-3 py-2 text-sm text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Random User
          </button>
        </div>
      </div>

      <div className="p-6">
        {testResult ? (
          // Result View
          <div className="space-y-6">
            <div className={`p-6 rounded-xl border-2 ${
              testResult.status === 'accepted' 
                ? 'bg-green-50 border-green-200' 
                : 'bg-red-50 border-red-200'
            }`}>
              <div className="flex items-center gap-4">
                <div className={`p-3 rounded-full ${
                  testResult.status === 'accepted' ? 'bg-green-100' : 'bg-red-100'
                }`}>
                  {testResult.status === 'accepted' ? (
                    <CheckCircle className="w-8 h-8 text-green-600" />
                  ) : (
                    <XCircle className="w-8 h-8 text-red-600" />
                  )}
                </div>
                <div>
                  <h3 className={`text-lg font-bold ${
                    testResult.status === 'accepted' ? 'text-green-800' : 'text-red-800'
                  }`}>
                    Referral {testResult.status === 'accepted' ? 'Accepted!' : 'Rejected'}
                  </h3>
                  <p className={testResult.status === 'accepted' ? 'text-green-700' : 'text-red-700'}>
                    {testResult.message}
                  </p>
                  {testResult.reason && (
                    <p className="text-sm text-gray-500 mt-1">Reason: {testResult.reason}</p>
                  )}
                </div>
              </div>
            </div>

            {/* Created User Info */}
            {createdUser && (
              <div className="p-4 bg-blue-50 rounded-lg border border-blue-100">
                <h4 className="font-semibold text-blue-900 mb-3">New User Created</h4>
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-blue-500 flex items-center justify-center text-white font-bold">
                    {createdUser.username.charAt(0).toUpperCase()}
                  </div>
                  <div>
                    <div className="font-medium text-blue-900">{createdUser.username}</div>
                    <div className="text-sm text-blue-600">{createdUser.email}</div>
                    <div className="text-xs text-blue-500 font-mono mt-1">ID: {createdUser.id.slice(0, 8)}...</div>
                  </div>
                </div>
              </div>
            )}

            {/* Rewards Distributed */}
            {testResult.rewards_distributed && testResult.rewards_distributed.length > 0 && (
              <div className="p-4 bg-yellow-50 rounded-lg border border-yellow-100">
                <h4 className="font-semibold text-yellow-900 mb-3">Rewards Distributed</h4>
                <div className="space-y-2">
                  {testResult.rewards_distributed.map((reward, idx) => (
                    <div key={idx} className="flex items-center justify-between p-2 bg-white rounded border border-yellow-200">
                      <div className="flex items-center gap-2">
                        <User className="w-4 h-4 text-yellow-600" />
                        <span className="font-medium text-yellow-900">{reward.username}</span>
                        <span className="text-xs text-yellow-600">(depth {reward.depth})</span>
                      </div>
                      <span className="font-bold text-green-600">+${reward.amount}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Referrer Info */}
            {selectedReferrer && testResult.status === 'accepted' && (
              <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
                <h4 className="font-semibold text-gray-900 mb-3">Referrer</h4>
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-green-500 flex items-center justify-center text-white font-bold">
                    {selectedReferrer.username.charAt(0).toUpperCase()}
                  </div>
                  <div>
                    <div className="font-medium text-gray-900">{selectedReferrer.username}</div>
                    <div className="text-sm text-gray-600">{selectedReferrer.email}</div>
                  </div>
                </div>
              </div>
            )}

            <button
              onClick={resetTest}
              className="w-full py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors flex items-center justify-center gap-2"
            >
              <UserPlus className="w-5 h-5" />
              Test Another Referral
            </button>
          </div>
        ) : (
          // Form View
          <div className="space-y-6">
            {/* New User Section */}
            <div className="space-y-4">
              <h3 className="font-semibold text-gray-800 flex items-center gap-2">
                <div className="w-6 h-6 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center text-sm font-bold">1</div>
                Create New User
              </h3>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Username
                  </label>
                  <input
                    type="text"
                    value={newUsername}
                    onChange={(e) => setNewUsername(e.target.value)}
                    placeholder="e.g., johndoe"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Email
                  </label>
                  <input
                    type="email"
                    value={newEmail}
                    onChange={(e) => setNewEmail(e.target.value)}
                    placeholder="e.g., john@example.com"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
              </div>
            </div>

            {/* Referrer Section */}
            <div className="space-y-4">
              <h3 className="font-semibold text-gray-800 flex items-center gap-2">
                <div className="w-6 h-6 rounded-full bg-green-100 text-green-600 flex items-center justify-center text-sm font-bold">2</div>
                Select Referrer (Optional)
              </h3>
              
              <div className="relative" ref={referrerRef}>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <Search className="h-4 w-4 text-gray-400" />
                  </div>
                  <input
                    type="text"
                    value={referrerQuery}
                    onChange={(e) => setReferrerQuery(e.target.value)}
                    placeholder="Search for referrer by username or email..."
                    className="block w-full pl-10 pr-10 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-green-500"
                  />
                  {referrerQuery && (
                    <button
                      onClick={clearReferrer}
                      className="absolute inset-y-0 right-0 pr-3 flex items-center"
                    >
                      <span className="text-gray-400 hover:text-gray-600">×</span>
                    </button>
                  )}
                  {isSearching && (
                    <div className="absolute inset-y-0 right-10 pr-3 flex items-center">
                      <div className="animate-spin h-4 w-4 border-2 border-green-500 border-t-transparent rounded-full"></div>
                    </div>
                  )}
                </div>

                {/* Search Results Dropdown */}
                {showDropdown && referrerResults.length > 0 && (
                  <div className="absolute z-50 mt-1 w-full bg-white shadow-lg rounded-lg border border-gray-200 max-h-60 overflow-auto">
                    <div className="py-2">
                      <div className="px-4 py-2 text-xs font-semibold text-gray-500 uppercase tracking-wider">
                        Select Referrer
                      </div>
                      {referrerResults.map((user) => (
                        <button
                          key={user.id}
                          onClick={() => handleSelectReferrer(user)}
                          className="w-full px-4 py-3 hover:bg-green-50 transition-colors flex items-center justify-between group"
                        >
                          <div className="flex items-center gap-3">
                            <div className={`w-8 h-8 rounded-full flex items-center justify-center text-white text-sm font-semibold ${
                              user.status === 'active' ? 'bg-green-500' : 
                              user.status === 'suspended' ? 'bg-red-500' : 'bg-yellow-500'
                            }`}>
                              {user.username.charAt(0).toUpperCase()}
                            </div>
                            <div className="text-left">
                              <div className="font-medium text-gray-900 group-hover:text-green-700">
                                {user.username}
                              </div>
                              <div className="text-xs text-gray-500">{user.email}</div>
                            </div>
                          </div>
                          <ChevronRight className="w-4 h-4 text-gray-400 group-hover:text-green-500" />
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {showDropdown && referrerQuery.length >= 2 && referrerResults.length === 0 && !isSearching && (
                  <div className="absolute z-50 mt-1 w-full bg-white shadow-lg rounded-lg border border-gray-200">
                    <div className="px-4 py-4 text-center text-gray-500">
                      <User className="w-8 h-8 mx-auto mb-2 text-gray-300" />
                      <p className="text-sm">No users found</p>
                    </div>
                  </div>
                )}
              </div>

              {/* Selected Referrer */}
              {selectedReferrer && (
                <div className="p-3 bg-green-50 rounded-lg border border-green-200 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-full bg-green-500 flex items-center justify-center text-white font-bold">
                      {selectedReferrer.username.charAt(0).toUpperCase()}
                    </div>
                    <div>
                      <div className="font-medium text-green-900">{selectedReferrer.username}</div>
                      <div className="text-xs text-green-600">Will be the referrer</div>
                    </div>
                  </div>
                  <button
                    onClick={clearReferrer}
                    className="text-green-600 hover:text-green-800"
                  >
                    <span className="text-lg">×</span>
                  </button>
                </div>
              )}
            </div>

            {/* Warning */}
            <div className="p-3 bg-yellow-50 rounded-lg border border-yellow-200 flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-yellow-600 flex-shrink-0 mt-0.5" />
              <div className="text-sm text-yellow-800">
                <p className="font-medium">Testing Tips:</p>
                <ul className="list-disc list-inside mt-1 space-y-1 text-yellow-700">
                  <li>Leave referrer empty to create user without referral</li>
                  <li>Try creating cycle: User A → B → C → A (should be rejected)</li>
                  <li>Try self-referral (should be rejected)</li>
                  <li>Velocity limit: max 10 referrals per hour</li>
                </ul>
              </div>
            </div>

            {/* Submit Button */}
            <button
              onClick={handleSubmit}
              disabled={isSubmitting || !newUsername || !newEmail}
              className="w-full py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
            >
              {isSubmitting ? (
                <>
                  <div className="animate-spin h-5 w-5 border-2 border-white border-t-transparent rounded-full"></div>
                  Processing...
                </>
              ) : (
                <>
                  <UserPlus className="w-5 h-5" />
                  {selectedReferrer ? 'Create User & Claim Referral' : 'Create User Only'}
                </>
              )}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

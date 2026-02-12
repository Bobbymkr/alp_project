/**
 * Settings Conflict Resolution
 * Handles conflicts when same setting is changed on multiple devices
 * 
 * Strategies:
 * 1. Last-Write-Wins (with timestamp)
 * 2. Vector Clocks (causality tracking)
 * 3. Manual Resolution (user decides)
 */



export interface SettingsVersion {
  key: string;
  value: unknown;
  timestamp: number;
  deviceId: string;
  version: number; // Incremental version per setting
  vectorClock: Map<string, number>; // Device -> event count
}

export interface Conflict {
  key: string;
  local: SettingsVersion;
  remote: SettingsVersion;
  type: 'concurrent' | 'causal' | 'divergent';
  resolution?: 'local' | 'remote' | 'manual';
}

export type ConflictResolutionStrategy = 
  | 'last_write_wins' 
  | 'vector_clock' 
  | 'manual' 
  | 'server_wins' 
  | 'client_wins';

class SettingsConflictResolver {
  private vectorClocks: Map<string, Map<string, number>> = new Map();
  private settingVersions: Map<string, number> = new Map();
  private deviceId: string;
  private strategy: ConflictResolutionStrategy;

  constructor(deviceId: string, strategy: ConflictResolutionStrategy = 'vector_clock') {
    this.deviceId = deviceId;
    this.strategy = strategy;
  }

  /**
   * Create a new settings version
   */
  createVersion(key: string, value: unknown): SettingsVersion {
    // Increment local version for this setting
    const currentVersion = this.settingVersions.get(key) || 0;
    const newVersion = currentVersion + 1;
    this.settingVersions.set(key, newVersion);

    // Update vector clock for this device
    const deviceClock = this.vectorClocks.get(this.deviceId) || new Map();
    const currentCount = deviceClock.get(this.deviceId) || 0;
    deviceClock.set(this.deviceId, currentCount + 1);
    this.vectorClocks.set(this.deviceId, deviceClock);

    return {
      key,
      value,
      timestamp: Date.now(),
      deviceId: this.deviceId,
      version: newVersion,
      vectorClock: new Map(deviceClock)
    };
  }

  /**
   * Detect and resolve conflicts
   */
  resolveConflict(local: SettingsVersion, remote: SettingsVersion): {
    winner: SettingsVersion;
    loser: SettingsVersion;
    conflict?: Conflict;
    merged?: unknown;
  } {
    switch (this.strategy) {
      case 'last_write_wins':
        return this.resolveLastWriteWins(local, remote);
      
      case 'vector_clock':
        return this.resolveVectorClock(local, remote);
      
      case 'server_wins':
        return { winner: remote, loser: local };
      
      case 'client_wins':
        return { winner: local, loser: remote };
      
      case 'manual':
        return this.resolveManual(local, remote);
      
      default:
        return this.resolveVectorClock(local, remote);
    }
  }

  /**
   * Last Write Wins Strategy
   * Simple: higher timestamp wins
   */
  private resolveLastWriteWins(
    local: SettingsVersion,
    remote: SettingsVersion
  ): { winner: SettingsVersion; loser: SettingsVersion } {
    if (remote.timestamp > local.timestamp) {
      // Remote is newer
      this.updateVectorClock(remote.vectorClock);
      return { winner: remote, loser: local };
    } else {
      // Local is newer or same time (device ID tie-breaker)
      if (remote.timestamp === local.timestamp && remote.deviceId > local.deviceId) {
        return { winner: remote, loser: local };
      }
      return { winner: local, loser: remote };
    }
  }

  /**
   * Vector Clock Strategy
   * Determines causality (happens-before relationship)
   */
  private resolveVectorClock(
    local: SettingsVersion,
    remote: SettingsVersion
  ): { 
    winner: SettingsVersion; 
    loser: SettingsVersion;
    conflict?: Conflict;
    merged?: unknown;
  } {
    const comparison = this.compareVectorClocks(
      local.vectorClock,
      remote.vectorClock
    );

    switch (comparison) {
      case 'before':
        // Local happened before remote
        this.updateVectorClock(remote.vectorClock);
        return { winner: remote, loser: local };
      
      case 'after':
        // Remote happened before local
        return { winner: local, loser: remote };
      
      case 'concurrent':
        // True conflict - concurrent modifications
        const conflict: Conflict = {
          key: local.key,
          local,
          remote,
          type: 'concurrent'
        };
        
        // Attempt automatic merge for simple types
        const merged = this.attemptMerge(local.value, remote.value);
        if (merged !== undefined) {
          return {
            winner: local,
            loser: remote,
            merged
          };
        }
        
        // Return conflict for manual resolution
        return {
          winner: local,
          loser: remote,
          conflict
        };
      
      case 'equal':
        // Same event, keep local
        return { winner: local, loser: remote };
    }
  }

  /**
   * Manual Resolution Strategy
   * Returns conflict for user to decide
   */
  private resolveManual(
    local: SettingsVersion,
    remote: SettingsVersion
  ): {
    winner: SettingsVersion;
    loser: SettingsVersion;
    conflict: Conflict;
  } {
    const conflict: Conflict = {
      key: local.key,
      local,
      remote,
      type: 'divergent',
      resolution: 'manual'
    };

    return {
      winner: local, // Default to local, but conflict requires resolution
      loser: remote,
      conflict
    };
  }

  /**
   * Compare two vector clocks
   * Returns: 'before', 'after', 'concurrent', or 'equal'
   */
  private compareVectorClocks(
    clock1: Map<string, number>,
    clock2: Map<string, number>
  ): 'before' | 'after' | 'concurrent' | 'equal' {
    const allDevices = new Set([...clock1.keys(), ...clock2.keys()]);
    
    let clock1Ahead = false;
    let clock2Ahead = false;

    for (const device of allDevices) {
      const count1 = clock1.get(device) || 0;
      const count2 = clock2.get(device) || 0;

      if (count1 > count2) {
        clock1Ahead = true;
      } else if (count2 > count1) {
        clock2Ahead = true;
      }
    }

    if (clock1Ahead && clock2Ahead) {
      return 'concurrent';
    } else if (clock1Ahead) {
      return 'after';
    } else if (clock2Ahead) {
      return 'before';
    } else {
      return 'equal';
    }
  }

  /**
   * Update local vector clock with remote events
   */
  private updateVectorClock(remoteClock: Map<string, number>): void {
    const localClock = this.vectorClocks.get(this.deviceId) || new Map();
    
    for (const [device, count] of remoteClock) {
      const localCount = localClock.get(device) || 0;
      if (count > localCount) {
        localClock.set(device, count);
      }
    }
    
    this.vectorClocks.set(this.deviceId, localClock);
  }

  /**
   * Attempt to merge conflicting values
   */
  private attemptMerge(localValue: unknown, remoteValue: unknown): unknown | undefined {
    // Try to merge arrays
    if (Array.isArray(localValue) && Array.isArray(remoteValue)) {
      return [...new Set([...localValue, ...remoteValue])];
    }

    // Try to merge objects (shallow)
    if (
      typeof localValue === 'object' && localValue !== null &&
      typeof remoteValue === 'object' && remoteValue !== null &&
      !Array.isArray(localValue) && !Array.isArray(remoteValue)
    ) {
      return { ...remoteValue, ...localValue };
    }

    // Cannot merge
    return undefined;
  }

  /**
   * Set resolution strategy
   */
  setStrategy(strategy: ConflictResolutionStrategy): void {
    this.strategy = strategy;
  }

  /**
   * Get current strategy
   */
  getStrategy(): ConflictResolutionStrategy {
    return this.strategy;
  }

  /**
   * Serialize state for persistence
   */
  serialize(): string {
    const state = {
      deviceId: this.deviceId,
      strategy: this.strategy,
      vectorClocks: Array.from(this.vectorClocks.entries()).map(
        ([device, clock]) => [device, Array.from(clock.entries())]
      ),
      settingVersions: Array.from(this.settingVersions.entries())
    };
    return JSON.stringify(state);
  }

  /**
   * Deserialize state from persistence
   */
  static deserialize(serialized: string): SettingsConflictResolver {
    const state = JSON.parse(serialized);
    const resolver = new SettingsConflictResolver(state.deviceId, state.strategy);
    
    // Restore vector clocks
    for (const [device, clockArray] of state.vectorClocks) {
      resolver.vectorClocks.set(device, new Map(clockArray));
    }
    
    // Restore setting versions
    for (const [key, version] of state.settingVersions) {
      resolver.settingVersions.set(key, version);
    }
    
    return resolver;
  }
}

// ============================================================================
// Settings Synchronization Manager
// ============================================================================

interface SyncState {
  pendingChanges: SettingsVersion[];
  lastSyncTime: number;
  isSyncing: boolean;
  conflicts: Conflict[];
}

class SettingsSyncManager {
  private resolver: SettingsConflictResolver;
  private state: SyncState;
  private onConflict: ((conflict: Conflict) => void) | undefined;

  constructor(deviceId: string, onConflict?: (conflict: Conflict) => void) {
    this.resolver = new SettingsConflictResolver(deviceId);
    this.state = {
      pendingChanges: [],
      lastSyncTime: 0,
      isSyncing: false,
      conflicts: []
    };
    this.onConflict = onConflict;
  }

  /**
   * Queue a local change for sync
   */
  queueChange(key: string, value: unknown): SettingsVersion {
    const version = this.resolver.createVersion(key, value);
    this.state.pendingChanges.push(version);
    return version;
  }

  /**
   * Apply remote changes with conflict resolution
   */
  applyRemoteChange(remoteVersion: SettingsVersion): {
    accepted: boolean;
    conflict: Conflict | undefined;
    merged: unknown | undefined;
  } {
    // Check if we have a pending change for this key
    const pendingIndex = this.state.pendingChanges.findIndex(
      v => v.key === remoteVersion.key
    );

    if (pendingIndex === -1) {
      // No local conflict, accept remote
      return { accepted: true, conflict: undefined, merged: undefined };
    }

    const localVersion = this.state.pendingChanges[pendingIndex];
    if (!localVersion) {
      return { accepted: true, conflict: undefined, merged: undefined };
    }
    
    // Resolve conflict
    const result = this.resolver.resolveConflict(localVersion, remoteVersion);

    if (result.conflict) {
      this.state.conflicts.push(result.conflict);
      if (this.onConflict) {
        this.onConflict(result.conflict);
      }
    }

    // Remove from pending (resolved)
    this.state.pendingChanges.splice(pendingIndex, 1);

    return {
      accepted: result.winner === remoteVersion,
      conflict: result.conflict,
      merged: result.merged
    };
  }

  /**
   * Get pending changes for sync
   */
  getPendingChanges(): SettingsVersion[] {
    return [...this.state.pendingChanges];
  }

  /**
   * Clear pending changes
   */
  clearPendingChanges(): void {
    this.state.pendingChanges = [];
  }

  /**
   * Get unresolved conflicts
   */
  getConflicts(): Conflict[] {
    return [...this.state.conflicts];
  }

  /**
   * Resolve a conflict manually
   */
  resolveConflict(conflictKey: string, resolution: 'local' | 'remote'): void {
    const index = this.state.conflicts.findIndex(c => c.key === conflictKey);
    if (index !== -1) {
      const conflict = this.state.conflicts[index];
      if (conflict) {
        conflict.resolution = resolution;
      }
      
      // Remove from conflicts
      this.state.conflicts.splice(index, 1);
    }
  }

  /**
   * Serialize state
   */
  serialize(): string {
    return JSON.stringify({
      resolver: this.resolver.serialize(),
      state: this.state
    });
  }

  /**
   * Deserialize state
   */
  static deserialize(serialized: string, onConflict?: (conflict: Conflict) => void): SettingsSyncManager {
    const data = JSON.parse(serialized);
    const manager = new SettingsSyncManager('', onConflict);
    manager.resolver = SettingsConflictResolver.deserialize(data.resolver);
    manager.state = data.state;
    return manager;
  }
}

export {
  SettingsConflictResolver,
  SettingsSyncManager
};

export default {
  SettingsConflictResolver,
  SettingsSyncManager
};

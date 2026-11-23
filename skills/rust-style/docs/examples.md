# Before / after

## Doc comments (rule 1)

Before:

```rust
pub struct Body {
    pub pos: Vec2,
    pub vel: Vec2,
    mass: f32,
}

fn clamp_speed(v: Vec2, max: f32) -> Vec2 { /* ... */ }
```

After:

```rust
/// A rigid body that the physics step moves.
///
/// [`World::integrate`] moves the bodies with the semi-implicit Euler method.
pub struct Body {
    /// Center of mass in world units (1 unit = 1 meter).
    pub pos: Vec2,

    /// Linear velocity in meters per second.
    pub vel: Vec2,

    /// Mass in kilograms. Always more than zero: [`Body::new`] rejects a body with zero mass.
    mass: f32,
}

/// Scales `v` down so that its length is not more than `max`. The direction does not change.
///
/// If the length of `v` is already in the limit, returns `v` with no change. `max` must
/// not be negative.
fn clamp_speed(v: Vec2, max: f32) -> Vec2 { /* ... */ }
```

Blank lines between documented fields are optional. Use them when the docs span several lines.

## No mod.rs (rule 2)

```text
Before                       After
src/net/mod.rs               src/net.rs
src/net/client.rs            src/net/client.rs
src/net/server.rs            src/net/server.rs
tests/common/mod.rs          tests/it/main.rs     (mod common; mod api;)
tests/api.rs                 tests/it/common.rs
                             tests/it/api.rs
```

## Separator comments (rule 3)

Before (`src/game.rs`):

```rust
// ---------------- Input ----------------
fn read_input() { /* ... */ }
fn map_keys() { /* ... */ }

// ---------------- Rendering ----------------
fn draw_board() { /* ... */ }
fn draw_hud() { /* ... */ }
```

After:

```rust
// src/game.rs
//! Game loop and top-level state.

mod input;
mod render;
```

```rust
// src/game/input.rs
//! Keyboard and gamepad input, mapped to game actions.

/// Polls the platform for pending input events.
fn read_input() { /* ... */ }
```

## Blank lines (rule 4)

Before:

```rust
fn spawn_wave(&mut self, wave: u32) -> usize {
    let count = 5 + wave as usize * 2;
    let speed = 1.0 + wave as f32 * 0.1;
    if self.enemies.len() + count > MAX_ENEMIES {
        return 0;
    }
    for i in 0..count {
        let pos = self.spawn_point(i);
        self.enemies.push(Enemy::new(pos, speed));
    }
    self.wave = wave;
    count
}
```

After:

```rust
/// Spawns the enemies of `wave` and returns how many were spawned.
///
/// If the wave has more enemies than [`MAX_ENEMIES`], spawns no enemies and returns 0.
fn spawn_wave(&mut self, wave: u32) -> usize {
    let count = 5 + usize::try_from(wave).expect("wave fits in usize") * 2;
    let speed = 1.0 + f32::from(u16::try_from(wave).unwrap_or(u16::MAX)) * 0.1;

    if self.enemies.len() + count > MAX_ENEMIES {
        return 0;
    }

    for i in 0..count {
        let pos = self.spawn_point(i);
        self.enemies.push(Enemy::new(pos, speed));
    }

    self.wave = wave;
    count
}
```

## Helper extraction (rule 5)

Before:

```rust
fn update(&mut self, dt: f32) {
    // apply gravity and integrate
    for b in &mut self.bodies {
        b.vel += GRAVITY * dt;
        b.pos += b.vel * dt;
    }
    // collide with floor
    for b in &mut self.bodies {
        if b.pos.y < 0.0 {
            b.pos.y = 0.0;
            if b.vel.y < 0.0 {
                b.vel.y = -b.vel.y * RESTITUTION;
            }
        }
    }
    // despawn far away bodies
    self.bodies.retain(|b| b.pos.length() < WORLD_RADIUS);
}
```

After:

```rust
/// Advances the world by `dt` seconds.
fn update(&mut self, dt: f32) {
    self.integrate(dt);
    self.resolve_floor_collisions();
    self.despawn_escaped();
}

/// Applies gravity, then moves each body by its velocity (semi-implicit Euler method).
fn integrate(&mut self, dt: f32) {
    for body in &mut self.bodies {
        body.vel += GRAVITY * dt;
        body.pos += body.vel * dt;
    }
}

/// Moves each body below the floor back to the floor. Then bounces it with [`RESTITUTION`].
fn resolve_floor_collisions(&mut self) {
    for body in self.bodies.iter_mut().filter(|b| b.pos.y < 0.0) {
        body.pos.y = 0.0;
        body.vel.y = bounce(body.vel.y);
    }
}

/// Reverses a downward vertical velocity and removes some energy.
///
/// An upward velocity does not change.
fn bounce(vy: f32) -> f32 {
    if vy < 0.0 { -vy * RESTITUTION } else { vy }
}

/// Removes the bodies that are outside the simulation area.
fn despawn_escaped(&mut self) {
    self.bodies.retain(|b| b.pos.length() < WORLD_RADIUS);
}
```

## Suppression (rule 6)

```rust
// Wrong
#[allow(clippy::cast_possible_truncation)]

// Right: the scope is small, the reason is given, and the lint reports when it becomes stale.
#[expect(clippy::cast_possible_truncation, reason = "tile index is bounded by GRID_SIZE (64)")]
fn tile_index(x: usize) -> u8 { x as u8 }
```

## Numeric behavior (rule 9)

Before:

```rust
fn slot(position: usize, base: u16) -> u16 {
    base + position as u16
}
```

After:

```rust
/// Returns the slot for `position`, offset from `base`.
///
/// # Errors
///
/// If `position` does not fit in a `u16`, or if the sum is more than `u16::MAX`, returns
/// [`Error::PositionOutOfRange`].
fn slot(position: usize, base: u16) -> Result<u16, Error> {
    let offset = u16::try_from(position).map_err(|_| Error::PositionOutOfRange)?;

    base.checked_add(offset).ok_or(Error::PositionOutOfRange)
}
```

Overflow semantics are chosen per operation, and the choice is visible:

```rust
let total = a.checked_add(b).ok_or(Error::Overflow)?; // overflow is an error
let volume = volume.saturating_add(step);              // clamping is the meaning
let hash = hash.wrapping_mul(FNV_PRIME);               // modular by design
```

## Failure contracts (rule 10)

Before:

```rust
pub fn inverse(matrix: &Matrix) -> Matrix {
    let det = matrix.determinant();
    matrix.adjugate().scale(1.0 / det)
}
```

After:

```rust
/// Computes the inverse of a square matrix.
///
/// # Errors
///
/// - If the matrix is not square, returns [`InversionError::NotSquare`].
/// - If `|det| <= tolerance`, returns [`InversionError::Singular`]. NaN or infinite
///   entries also cause this error, because then the determinant is not finite.
pub fn inverse(matrix: &Matrix, tolerance: f64) -> Result<Matrix, InversionError> {
    if !matrix.is_square() {
        return Err(InversionError::NotSquare);
    }

    let det = matrix.determinant();
    if !det.is_finite() || det.abs() <= tolerance {
        return Err(InversionError::Singular);
    }

    Ok(matrix.adjugate().scale(det.recip()))
}
```

Bounded search: the limits are part of the signature, and they are checked before memory
grows.

```rust
/// Upper limits for one [`astar`] search. If the search goes past one limit, it stops.
pub struct SearchLimits {
    /// The maximum number of nodes in the open set at one time.
    pub max_open: usize,

    /// The maximum number of node expansions. After this number, the search stops.
    pub max_expansions: usize,
}

/// The reason that a search stopped without a path.
pub enum SearchError {
    /// There is no path from the start node to the goal.
    NoPath,

    /// The search reached a [`SearchLimits`] limit. The field tells which limit.
    LimitExceeded(Limit),
}

/// Adds `node` to the open set. If the open set is full, returns an error.
fn push_open(
    open: &mut BinaryHeap<Node>,
    node: Node,
    limits: &SearchLimits,
) -> Result<(), SearchError> {
    if open.len() >= limits.max_open {
        return Err(SearchError::LimitExceeded(Limit::OpenSet));
    }

    open.push(node);
    Ok(())
}
```

"use strict";

const WIDTH = 1280;
const HEIGHT = 720;
const PLAY_WIDTH = 1000;
const TOP_HEIGHT = 72;
const SHOP_X = 1000;

const COLORS = {
  sky: "#99e0ff",
  ocean: "#2dabd1",
  waterDark: "#1e89b1",
  sand: "#f6da9d",
  path: "#f2be6f",
  white: "#ffffff",
  ink: "#18324e",
  red: "#e14c4c",
  green: "#52be70",
  gold: "#ffca44",
  shop: "#233e5c",
  button: "#39a67e",
  buttonDark: "#25765b",
};

const MAP_NAMES = [
  "Harbor", "River Bend", "Coral Loop", "Storm Strait",
  "Island Maze", "Deep Canyon", "Pirate Cove", "Lagoon Spiral",
];

const ROUTES = [
  [[500, -30], [500, 115], [760, 115], [760, 255], [330, 255], [330, 410], [690, 410], [690, 560], [500, 560], [500, HEIGHT + 25]],
  [[180, -30], [180, 150], [820, 150], [820, 300], [420, 300], [420, 460], [740, 460], [740, 590], [500, 590], [500, HEIGHT + 25]],
  [[650, -30], [650, 130], [250, 130], [250, 290], [780, 290], [780, 440], [360, 440], [360, 590], [500, 590], [500, HEIGHT + 25]],
  [[500, -30], [500, 100], [220, 100], [220, 220], [780, 220], [780, 350], [220, 350], [220, 480], [600, 480], [600, 590], [500, 590], [500, HEIGHT + 25]],
  [[500, -30], [500, 120], [820, 120], [820, 220], [300, 220], [300, 340], [700, 340], [700, 470], [260, 470], [260, 590], [500, 590], [500, HEIGHT + 25]],
  [[180, -30], [180, 110], [350, 110], [350, 260], [760, 260], [760, 390], [520, 390], [520, 520], [820, 520], [820, 590], [500, 590], [500, HEIGHT + 25]],
  [[720, -30], [720, 170], [280, 170], [280, 330], [680, 330], [680, 430], [180, 430], [180, 590], [500, 590], [500, HEIGHT + 25]],
  [[380, -30], [380, 100], [650, 100], [650, 230], [240, 230], [240, 380], [820, 380], [820, 500], [460, 500], [460, 590], [500, 590], [500, HEIGHT + 25]],
];

const MAP_UNLOCK_ROUNDS = [0, 0, 0, 0, 10, 20, 30, 40];
const BOSS_NAMES = [
  "The Great White", "Maw of the Deep", "Dreadfin", "Abyssal King", "Leviathan",
];
const SPEEDY_TYPES = new Set([5, 35, 55, 75, 95]);
const ARMORED_TYPES = new Set([15, 25, 45, 65, 85]);
const SPLITTER_TYPES = new Set([26, 36, 46, 66, 86, 96]);
const DIFFICULTIES = {
  Easy: { health: 12, money: 75, enemyHealth: 0.8, enemySpeed: 0.85, reward: 1.15 },
  Normal: { health: 10, money: 50, enemyHealth: 1, enemySpeed: 1, reward: 1 },
  Hard: { health: 8, money: 100, enemyHealth: 1.25, enemySpeed: 1.15, reward: 0.85 },
};
const TOWER_SPECS = {
  net: { name: "Net Tower", cost: 50, range: 115, damage: 12, cooldown: 0.75, detail: "Fast shots; slows targets" },
  trap: { name: "Trap Tower", cost: 100, range: 82, damage: 22, cooldown: 1.1, detail: "Heavy splash damage" },
  lighthouse: { name: "Lighthouse", cost: 500, range: 180, damage: 65, cooldown: 0.9, detail: "Long range; excels vs ships" },
  trident: { name: "Trident Cannon", cost: 2500, range: 220, damage: 220, cooldown: 0.55, detail: "Heavy hit; splashes nearby" },
};
const SAVE_KEY = "shark-td-browser-save-v1";

const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");
const liveStatus = document.getElementById("status");

function todayString() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

function defaultProgress() {
  return {
    highRound: 0,
    catchTotal: 0,
    achievements: [],
    dailyCatches: 0,
    dailyDate: "",
  };
}

function loadProgress() {
  try {
    const stored = localStorage.getItem(SAVE_KEY);
    if (!stored) return defaultProgress();
    const parsed = JSON.parse(stored);
    return {
      highRound: Math.max(0, Number(parsed.highRound) || 0),
      catchTotal: Math.max(0, Number(parsed.catchTotal) || 0),
      achievements: Array.isArray(parsed.achievements) ? parsed.achievements : [],
      dailyCatches: Math.max(0, Number(parsed.dailyCatches) || 0),
      dailyDate: typeof parsed.dailyDate === "string" ? parsed.dailyDate : "",
    };
  } catch (error) {
    console.error("Could not load the browser save:", error);
    return defaultProgress();
  }
}

const savedProgress = loadProgress();
const game = {
  state: "title",
  mapIndex: 0,
  difficulty: "Normal",
  highScore: savedProgress.highRound,
  catchTotal: savedProgress.catchTotal,
  achievements: new Set(savedProgress.achievements),
  dailyCatches: savedProgress.dailyCatches,
  dailyDate: savedProgress.dailyDate,
  money: 0,
  health: 0,
  round: 0,
  roundActive: false,
  nextWave: [],
  spawnQueue: [],
  spawnTimer: 0,
  bossWarningTimer: 0,
  bossWarningText: "",
  towers: [],
  enemies: [],
  projectiles: [],
  effects: [],
  selectedTower: null,
  placementType: null,
  paused: false,
  muted: false,
  speed: 1,
  animationTime: 0,
  tutorialStep: 0,
  showTutorial: true,
  pointer: { x: 0, y: 0 },
  notice: "",
  noticeTimer: 0,
};

function setScreen(state, announcement) {
  game.state = state;
  const message = announcement || `Shark TD ${state} screen`;
  liveStatus.textContent = message;
  canvas.setAttribute("aria-label", message);
}

function saveProgress() {
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify({
      highRound: game.highScore,
      catchTotal: game.catchTotal,
      achievements: [...game.achievements].sort(),
      dailyCatches: game.dailyCatches,
      dailyDate: game.dailyDate,
    }));
  } catch (error) {
    console.error("Could not save browser progress:", error);
    game.notice = "Progress could not be saved in this browser.";
    game.noticeTimer = 4;
  }
}

function playTone(frequency, duration = 0.12, volume = 0.035) {
  if (game.muted) return;
  const AudioContextClass = window.AudioContext || window.webkitAudioContext;
  if (!AudioContextClass) return;
  try {
    game.audioContext ||= new AudioContextClass();
    if (game.audioContext.state === "suspended") {
      game.audioContext.resume().catch(error => {
        console.warn("Browser audio could not start:", error);
      });
    }
    const oscillator = game.audioContext.createOscillator();
    const gain = game.audioContext.createGain();
    oscillator.type = "triangle";
    oscillator.frequency.value = frequency;
    gain.gain.setValueAtTime(volume, game.audioContext.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, game.audioContext.currentTime + duration);
    oscillator.connect(gain);
    gain.connect(game.audioContext.destination);
    oscillator.start();
    oscillator.stop(game.audioContext.currentTime + duration);
  } catch (error) {
    console.warn("Browser sound effect failed:", error);
  }
}

function playSound(name) {
  const tones = {
    purchase: 523.25,
    upgrade: 659.25,
    sell: 196,
    round: 329.63,
    catch: 880,
    escape: 130.81,
    gameover: 98,
    win: 987.77,
    boss: 740,
  };
  if (tones[name]) playTone(tones[name], name === "gameover" ? 0.45 : 0.14);
}

function difficultyPreset() {
  return DIFFICULTIES[game.difficulty];
}

function resetRun() {
  const preset = difficultyPreset();
  game.money = preset.money;
  game.health = preset.health;
  game.round = 0;
  game.roundActive = false;
  game.nextWave = buildWave(1);
  game.spawnQueue = [];
  game.spawnTimer = 0;
  game.bossWarningTimer = 0;
  game.bossWarningText = "";
  game.towers = [];
  game.enemies = [];
  game.projectiles = [];
  game.effects = [];
  game.selectedTower = null;
  game.placementType = null;
  game.paused = false;
  game.speed = 1;
  game.tutorialStep = 0;
  game.showTutorial = true;
}

function availableEnemyTypes(roundNumber) {
  if (roundNumber <= 1) return [1];
  const available = [];
  for (let type = 1; type <= Math.min(5, roundNumber); type += 1) available.push(type);
  if (roundNumber >= 6) {
    for (let type = 6; type <= Math.min(10, roundNumber); type += 1) available.push(type);
  }
  if (roundNumber >= 11) {
    for (let type = 11; type <= Math.min(25, roundNumber); type += 1) available.push(type);
  }
  if (roundNumber >= 26) {
    for (let type = 26; type <= Math.min(49, roundNumber); type += 1) available.push(type);
  }
  if (roundNumber >= 51) {
    for (let type = 50; type <= Math.min(100, roundNumber); type += 1) available.push(type);
  }
  return available;
}

function buildWave(roundNumber) {
  const openingWaves = {
    1: [[1, 5]],
    2: [[1, 6], [2, 2]],
    3: [[1, 7], [2, 3]],
    4: [[2, 6], [3, 2]],
    5: [[1, 5], [3, 4], [5, 1]],
    6: [[2, 5], [4, 3], [6, 2]],
    7: [[2, 6], [4, 3], [7, 1]],
    8: [[3, 6], [5, 3], [8, 1]],
    9: [[4, 6], [6, 3], [9, 1]],
    10: [[4, 7], [7, 3], [10, 1]],
  };
  if (openingWaves[roundNumber]) return openingWaves[roundNumber].map(pair => [...pair]);

  const available = availableEnemyTypes(roundNumber);
  const featured = available[available.length - 1];
  const count = Math.min(5 + roundNumber * 2, 45);
  const featuredCount = Math.max(1, Math.floor(count / 4));
  const supporting = available.slice(Math.max(0, available.length - 3), -1);
  const composition = [[featured, featuredCount]];
  if (supporting.length) {
    const supportCount = count - featuredCount;
    const quotient = Math.floor(supportCount / supporting.length);
    const remainder = supportCount % supporting.length;
    supporting.forEach((type, index) => {
      const amount = quotient + (index < remainder ? 1 : 0);
      if (amount > 0) composition.push([type, amount]);
    });
  } else {
    composition[0][1] = count;
  }
  return composition;
}

function enemyBaseName(type) {
  if (type >= 50) return `Titanic ${type}`;
  if (type >= 26) return `Monster ${type}`;
  if (type >= 11) return `Ship ${type}`;
  if (type >= 6) return `Octopus ${type}`;
  return `Shark ${type}`;
}

function enemyLabel(type) {
  const base = enemyBaseName(type);
  if (SPEEDY_TYPES.has(type)) return `Swift ${base}`;
  if (ARMORED_TYPES.has(type)) return `Armored ${base}`;
  if (SPLITTER_TYPES.has(type)) return `Splitter ${base}`;
  return base;
}

function waveSummary() {
  return game.nextWave.slice(0, 3)
    .map(([type, count]) => `${count}x ${enemyLabel(type)}`)
    .join(", ");
}

function bossNameForRound(roundNumber) {
  return BOSS_NAMES[(Math.floor(roundNumber / 10) - 1) % BOSS_NAMES.length];
}

function startRound() {
  if (game.roundActive) return;
  game.round += 1;
  game.spawnQueue = [];
  game.nextWave.forEach(([type, count]) => {
    for (let index = 0; index < count; index += 1) {
      game.spawnQueue.push({ type, boss: false });
    }
  });
  for (let index = game.spawnQueue.length - 1; index > 0; index -= 1) {
    const swapIndex = Math.floor(Math.random() * (index + 1));
    [game.spawnQueue[index], game.spawnQueue[swapIndex]] =
      [game.spawnQueue[swapIndex], game.spawnQueue[index]];
  }
  if (game.round % 10 === 0) {
    game.bossWarningText = bossNameForRound(game.round);
    const bossType = Math.max(...game.nextWave.map(pair => pair[0]));
    game.spawnQueue.unshift({ type: bossType, boss: true });
    game.bossWarningTimer = 4.5;
  }
  game.spawnTimer = 0;
  game.roundActive = true;
  advanceTutorial(2);
  playSound("round");
}

function routeForGame() {
  return ROUTES[game.mapIndex];
}

function spawnEnemy() {
  if (!game.spawnQueue.length) return;
  const queued = game.spawnQueue.shift();
  const enemy = new Enemy(queued.type, routeForGame(), queued.boss);
  const preset = difficultyPreset();
  enemy.maxHealth = Math.floor(enemy.maxHealth * preset.enemyHealth);
  enemy.health = enemy.maxHealth;
  enemy.speed = Math.min(enemy.speed * preset.enemySpeed, 190);
  enemy.reward = Math.floor(enemy.reward * preset.reward);
  game.enemies.push(enemy);
}

class Enemy {
  constructor(type, route, isBoss = false, isSplitChild = false) {
    this.type = type;
    this.route = route;
    this.isBoss = isBoss;
    this.isSplitChild = isSplitChild;
    this.bossName = isBoss ? bossNameForRound(game.round) : "";
    this.isOctopus = type >= 6 && type <= 10;
    this.isShip = type >= 11 && type <= 25;
    this.isSeaMonster = type >= 26 && type <= 49;
    this.isTitanic = type >= 50;
    this.isSpeedy = !isBoss && !isSplitChild && SPEEDY_TYPES.has(type);
    this.isArmored = !isBoss && !isSplitChild && ARMORED_TYPES.has(type);
    this.isSplitter = !isBoss && !isSplitChild && SPLITTER_TYPES.has(type);
    this.maxHealth = (14 * type + 12) * (isBoss ? 6 : 1);
    this.health = this.maxHealth;
    this.speed = Math.min(48 + type * 3, 150);
    if (this.isSpeedy) this.speed = Math.min(this.speed * 1.45, 180);
    this.reward = 5 * type * (isBoss ? 3 : 1);
    this.routeIndex = 0;
    [this.x, this.y] = route[0];
    this.slowTimer = 0;
    this.bossSurgeCooldown = 3;
    this.bossSurgeTimer = 0;
    this.bossSurging = false;
    this.visualScale = isSplitChild ? 0.65 : 1;
  }

  takeDamage(damage) {
    this.health -= damage * (this.isArmored ? 0.65 : 1);
  }

  splitChildren() {
    if (!this.isSplitter) return [];
    return [-10, 10].map(offset => {
      const child = new Enemy(this.type, this.route, false, true);
      child.x = this.x + offset;
      child.y = this.y + Math.trunc(offset / 2);
      child.routeIndex = this.routeIndex;
      child.maxHealth = Math.max(1, Math.floor(this.maxHealth * 0.25));
      child.health = child.maxHealth;
      child.speed = this.speed;
      child.reward = Math.max(1, Math.floor(this.reward * 0.1));
      return child;
    });
  }

  name() {
    if (this.isSplitChild) return `Splitling ${this.type}`;
    if (this.isBoss) return this.bossSurging ? `${this.bossName} - Tidal Surge!` : this.bossName;
    const base = enemyBaseName(this.type);
    if (this.isSpeedy) return `Swift ${base}`;
    if (this.isArmored) return `Armored ${base}`;
    if (this.isSplitter) return `Splitter ${base}`;
    return base;
  }

  update(dt) {
    if (this.routeIndex >= this.route.length - 1) return true;
    const [targetX, targetY] = this.route[this.routeIndex + 1];
    const dx = targetX - this.x;
    const dy = targetY - this.y;
    const distance = Math.hypot(dx, dy);
    if (distance < 2) {
      this.routeIndex += 1;
      return this.routeIndex >= this.route.length - 1;
    }

    this.slowTimer = Math.max(0, this.slowTimer - dt);
    if (this.isBoss) {
      if (this.bossSurgeTimer > 0) {
        this.bossSurgeTimer = Math.max(0, this.bossSurgeTimer - dt);
      } else {
        this.bossSurgeCooldown -= dt;
        if (this.bossSurgeCooldown <= 0) {
          this.bossSurgeTimer = 1.2;
          this.bossSurgeCooldown = 5;
        }
      }
      this.bossSurging = this.bossSurgeTimer > 0;
    }
    const surge = this.bossSurging ? 1.7 : 1;
    const slow = this.slowTimer > 0 ? 0.65 : 1;
    const step = this.speed * slow * surge * dt;
    if (step >= distance) {
      this.x = targetX;
      this.y = targetY;
      this.routeIndex += 1;
    } else if (distance > 0) {
      this.x += (dx / distance) * step;
      this.y += (dy / distance) * step;
    }
    return false;
  }

  draw() {
    const size = Math.floor((this.isBoss
      ? 42 + Math.min(Math.floor(this.type / 5), 20)
      : 24 + this.type) * this.visualScale);
    const tailWag = Math.sin(game.animationTime * 12 + this.x * 0.08) * 5;
    ctx.save();
    ctx.translate(this.x, this.y);

    if (this.isBoss) {
      ctx.fillStyle = "#374b78";
      ellipse(-5, 0, size, size * 0.5);
      ctx.fillStyle = "#283a64";
      polygon([[-size + 8, 0], [-size - 28, -22 + tailWag], [-size - 25, 24 - tailWag]]);
      polygon([[-12, -size / 2 + 5], [2, -size - 12], [18, -size / 2 + 8]]);
      ctx.fillStyle = COLORS.white;
      circle(19, -10, 7);
      ctx.fillStyle = COLORS.ink;
      circle(21, -10, 3);
    } else if (this.isShip) {
      const shipSize = Math.floor((24 + Math.min(this.type - 10, 15)) * this.visualScale);
      ctx.fillStyle = this.type < 18 ? "#aa5c37" : "#87462d";
      polygon([[-shipSize, 0], [shipSize, 0], [shipSize - 8, 18], [-shipSize + 8, 18]]);
      ctx.fillStyle = "#e8d2aa";
      fillRect(-shipSize / 2, -28, shipSize, 28);
      ctx.fillStyle = "#553728";
      fillRect(-4, -43, 8, 15);
      ctx.strokeStyle = "#f5f5dc";
      ctx.lineWidth = 3;
      line(0, -43, 0, -65);
      ctx.fillStyle = "#fafaf0";
      polygon([[0, -62], [28, -48], [0, -43]]);
    } else if (this.isOctopus) {
      ctx.strokeStyle = "#6e3791";
      ctx.lineWidth = 7;
      for (let offset = -24; offset <= 24; offset += 8) {
        const sway = Math.sin(game.animationTime * 8 + offset * 0.15) * 5;
        line(offset, size - 5, offset + offset / 3 + sway, size + 12 + sway);
      }
      ctx.fillStyle = "#9b50be";
      circle(0, 0, size);
      ctx.fillStyle = COLORS.white;
      circle(-9, -7, 5);
      circle(9, -7, 5);
      ctx.fillStyle = COLORS.ink;
      circle(-8, -7, 2);
      circle(10, -7, 2);
    } else if (this.isTitanic) {
      const titanSize = Math.floor((38 + Math.min(this.type - 50, 20)) * this.visualScale);
      ctx.fillStyle = "#374b5f";
      circle(0, 0, titanSize);
      ctx.fillStyle = "#1e2d41";
      roundedRect(-titanSize, -8, titanSize * 2, titanSize / 2, 10, true);
      for (const offset of [-24, 0, 24]) {
        ctx.fillStyle = "#4b5f73";
        circle(offset, -12, 10);
      }
      ctx.fillStyle = COLORS.gold;
      circle(-14, -8, 5);
      circle(14, -8, 5);
    } else if (this.isSeaMonster) {
      const monsterSize = Math.floor((30 + Math.min(this.type - 26, 20)) * this.visualScale);
      ctx.fillStyle = "#2d786e";
      circle(0, 0, monsterSize);
      for (const angle of [0.2, 1.5, 2.8, 4.1, 5.4]) {
        const eyeX = Math.cos(angle) * monsterSize * 0.65;
        const eyeY = Math.sin(angle) * monsterSize * 0.65;
        ctx.fillStyle = "#aae6d2";
        circle(eyeX, eyeY, 7);
        ctx.fillStyle = COLORS.ink;
        circle(eyeX, eyeY, 3);
      }
      ctx.fillStyle = "#1e554b";
      polygon([[-monsterSize, 5], [-monsterSize - 18, 28], [-monsterSize / 2, 16]]);
    } else {
      ctx.fillStyle = "#505f87";
      polygon([[-14, 0], [-34, -16 + tailWag], [-31, 9 - tailWag], [-14, 0]]);
      ctx.fillStyle = "#645f9b";
      ellipse(-2, 0, size, size * 0.68);
      polygon([[-5, -size / 2], [-18, -size], [1, -size / 2 + 2]]);
      polygon([[size - 3, 0], [size + 9, -10], [size + 9, 10]]);
      ctx.fillStyle = COLORS.white;
      circle(9, -7, 4);
      ctx.fillStyle = COLORS.ink;
      circle(10, -7, 2);
    }

    if (this.isSpeedy || this.isArmored || this.isSplitter) {
      ctx.beginPath();
      ctx.arc(0, 0, size + 7, 0, Math.PI * 2);
      ctx.lineWidth = this.isArmored ? 4 : 3;
      ctx.strokeStyle = this.isSpeedy ? "#69ebfa"
        : this.isArmored ? "#cdd7e1" : "#87f587";
      ctx.stroke();
    }
    if (this.isBoss && this.bossSurging) {
      ctx.beginPath();
      ctx.arc(0, 0, size + 10, 0, Math.PI * 2);
      ctx.lineWidth = 4;
      ctx.strokeStyle = COLORS.gold;
      ctx.stroke();
    }
    if (this.slowTimer > 0) {
      ctx.beginPath();
      ctx.arc(0, 0, size + 5, 0, Math.PI * 2);
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#a0f0ff";
      ctx.stroke();
    }
    ctx.restore();

    const barWidth = this.isBoss ? 112 : (this.isSplitChild ? 36 : 48);
    const barY = this.y - size - 16;
    roundedRect(this.x - barWidth / 2 - 2, barY - 2, barWidth + 4, 10, 4, true, COLORS.ink);
    const healthRatio = Math.max(0, this.health / this.maxHealth);
    roundedRect(this.x - barWidth / 2, barY, barWidth * healthRatio, 6, 3, true,
      this.isBoss ? COLORS.red : healthRatio > 0.5 ? COLORS.green : COLORS.red);
    ctx.textAlign = "center";
    ctx.font = "bold 12px Trebuchet MS, Arial, sans-serif";
    ctx.lineWidth = 3;
    ctx.strokeStyle = "rgba(24, 50, 78, 0.85)";
    ctx.strokeText(this.name(), this.x, barY - 20);
    ctx.fillStyle = COLORS.white;
    ctx.fillText(this.name(), this.x, barY - 20);
    ctx.font = "bold 12px Trebuchet MS, Arial, sans-serif";
    ctx.strokeText(String(Math.max(0, Math.floor(this.health))), this.x, barY - 7);
    ctx.fillStyle = COLORS.white;
    ctx.fillText(String(Math.max(0, Math.floor(this.health))), this.x, barY - 7);
  }
}

function ellipse(x, y, radiusX, radiusY) {
  ctx.beginPath();
  ctx.ellipse(x, y, Math.max(1, radiusX), Math.max(1, radiusY), 0, 0, Math.PI * 2);
  ctx.fill();
}

function circle(x, y, radius) {
  ctx.beginPath();
  ctx.arc(x, y, Math.max(1, radius), 0, Math.PI * 2);
  ctx.fill();
}

function line(x1, y1, x2, y2) {
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
}

function polygon(points) {
  if (!points.length) return;
  ctx.beginPath();
  ctx.moveTo(points[0][0], points[0][1]);
  for (let index = 1; index < points.length; index += 1) {
    ctx.lineTo(points[index][0], points[index][1]);
  }
  ctx.closePath();
  ctx.fill();
}

function fillRect(x, y, width, height, radius = 0) {
  if (radius) roundedRect(x, y, width, height, radius, true);
  else ctx.fillRect(x, y, width, height);
}

function roundedRect(x, y, width, height, radius, fill, color, strokeWidth = 2) {
  const r = Math.min(radius, Math.abs(width) / 2, Math.abs(height) / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + width - r, y);
  ctx.quadraticCurveTo(x + width, y, x + width, y + r);
  ctx.lineTo(x + width, y + height - r);
  ctx.quadraticCurveTo(x + width, y + height, x + width - r, y + height);
  ctx.lineTo(x + r, y + height);
  ctx.quadraticCurveTo(x, y + height, x, y + height - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
  if (fill) {
    ctx.fillStyle = typeof fill === "string" ? fill : color;
    ctx.fill();
  }
  if (color) {
    ctx.strokeStyle = color;
    ctx.lineWidth = strokeWidth;
    ctx.stroke();
  }
}

function drawText(text, x, y, size, color = COLORS.white, align = "left", weight = 700, maxWidth) {
  ctx.fillStyle = color;
  ctx.font = `${weight} ${size}px Trebuchet MS, Arial, sans-serif`;
  ctx.textAlign = align;
  ctx.textBaseline = "alphabetic";
  if (maxWidth) ctx.fillText(text, x, y, maxWidth);
  else ctx.fillText(text, x, y);
}

function drawButton(x, y, width, height, label, enabled = true, color = COLORS.button, fontSize = 18) {
  roundedRect(x, y, width, height, 12, enabled ? color : "#647882", COLORS.ink, 3);
  drawText(label, x + width / 2, y + height / 2 + fontSize * 0.34, fontSize, COLORS.white, "center");
}

function makeTower(x, y, type) {
  const spec = TOWER_SPECS[type];
  return {
    x, y, type,
    level: 1,
    range: spec.range,
    damage: spec.damage,
    cooldown: spec.cooldown,
    timer: 0,
    recoil: 0,
    cost: spec.cost,
    spent: 0,
    upgradePath: "Power",
    upgradeCost: 75,
  };
}

function upgradeTower(tower) {
  tower.level += 1;
  if (tower.upgradePath === "Power") {
    tower.damage += Math.max(8, Math.floor(tower.damage * 0.35));
    tower.range += 8;
  } else {
    tower.cooldown = Math.max(0.22, tower.cooldown * 0.82);
    tower.range += 5;
  }
  tower.spent += tower.upgradeCost;
  tower.upgradeCost = 75 + (tower.level - 1) * 50;
}

function drawTower(tower, selected = false) {
  const x = tower.x;
  const y = tower.y;
  const recoil = Math.floor(6 * Math.min(1, tower.recoil / 0.18));
  if (selected) {
    ctx.beginPath();
    ctx.arc(x, y, 44, 0, Math.PI * 2);
    ctx.lineWidth = 3;
    ctx.strokeStyle = COLORS.gold;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(x, y, tower.range, 0, Math.PI * 2);
    ctx.lineWidth = 2;
    ctx.strokeStyle = "rgba(255,255,255,0.6)";
    ctx.stroke();
  }
  ctx.fillStyle = "#7d5232";
  circle(x, y, 23);
  ctx.lineWidth = 4;
  ctx.strokeStyle = "#5b3a26";
  ctx.beginPath();
  ctx.arc(x, y, 23, 0, Math.PI * 2);
  ctx.stroke();

  if (tower.type === "lighthouse") {
    ctx.fillStyle = "#eeeed2";
    polygon([[x - 15, y + 18], [x - 9, y - 38 + recoil], [x + 9, y - 38 + recoil], [x + 15, y + 18]]);
    ctx.fillStyle = COLORS.red;
    fillRect(x - 12, y - 18 + recoil, 24, 10);
    ctx.fillStyle = "#fff8aa";
    circle(x, y - 43 + recoil, 14);
    ctx.fillStyle = "#ffcd52";
    circle(x, y - 43 + recoil, 8);
  } else if (tower.type === "trident") {
    ctx.fillStyle = "#235f99";
    circle(x, y - 18 + recoil, 14);
    ctx.strokeStyle = COLORS.gold;
    ctx.lineWidth = 4;
    line(x, y - 31 + recoil, x, y - 5 + recoil);
    line(x, y - 31 + recoil, x - 9, y - 21 + recoil);
    line(x, y - 31 + recoil, x + 9, y - 21 + recoil);
  } else {
    ctx.fillStyle = "#d29a5b";
    roundedRect(x - 16, y - 30 + recoil, 32, 22, 7, true);
    if (tower.type === "net") {
      ctx.fillStyle = "#46b4ca";
      circle(x, y - 20 + recoil, 12);
      ctx.fillStyle = COLORS.white;
      circle(x - 4, y - 24 + recoil, 3);
    } else {
      ctx.fillStyle = "#afb4b9";
      circle(x, y - 20 + recoil, 12);
      ctx.strokeStyle = "#46484c";
      ctx.lineWidth = 4;
      line(x - 8, y - 28 + recoil, x + 8, y - 12 + recoil);
      line(x + 8, y - 28 + recoil, x - 8, y - 12 + recoil);
    }
  }
  if (tower.recoil > 0.13) {
    ctx.fillStyle = COLORS.gold;
    circle(x, y - 36 + recoil, 4);
  }
  roundedRect(x - 10, y - 9, 20, 18, 7, COLORS.gold, COLORS.ink, 1);
  drawText(String(tower.level), x, y + 5, 13, COLORS.ink, "center");
}

function addEffect(text, x, y, color = COLORS.gold, life = 1) {
  game.effects.push({ kind: "text", text, x, y, color, life, maxLife: life });
}

function addSplash(x, y, color = "#aaf0ff", maxRadius = 34) {
  game.effects.push({
    kind: "splash", x, y, color, radius: 4, maxRadius, life: 0.38, maxLife: 0.38,
  });
}

function addBubbleBurst(x, y, color = "#c3f5ff", count = 8) {
  for (let index = 0; index < count; index += 1) {
    const angle = Math.random() * Math.PI * 2;
    const speed = 20 + Math.random() * 45;
    game.effects.push({
      kind: "bubble",
      x,
      y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      radius: 2 + Math.random() * 5,
      color,
      life: 0.6 + Math.random() * 0.5,
      maxLife: 1.1,
    });
  }
}

function registerCatch() {
  const today = todayString();
  if (game.dailyDate !== today) {
    game.dailyDate = today;
    game.dailyCatches = 0;
  }
  game.dailyCatches += 1;
  game.catchTotal += 1;
  if (game.catchTotal >= 10) game.achievements.add("Net Rookie");
  if (game.catchTotal >= 50) game.achievements.add("Shark Hunter");
  if (game.catchTotal >= 100) game.achievements.add("Ocean Defender");
}

function spawnChildEnemies(enemy) {
  return enemy.splitChildren();
}

function updateTowers(dt) {
  for (const tower of game.towers) {
    tower.recoil = Math.max(0, tower.recoil - dt);
    tower.timer -= dt;
    if (tower.timer > 0) continue;
    const candidates = game.enemies.filter(enemy =>
      Math.hypot(enemy.x - tower.x, enemy.y - tower.y) <= tower.range);
    if (!candidates.length) continue;
    const target = candidates.reduce((best, enemy) =>
      enemy.routeIndex > best.routeIndex ? enemy : best);
    if (tower.type === "lighthouse") {
      target.takeDamage(target.isShip ? tower.damage : 4);
      game.projectiles.push({
        type: "beam", x: tower.x, y: tower.y - 24, target, life: 0.12,
        impactPosition: { x: target.x, y: target.y },
      });
    } else {
      game.projectiles.push({
        type: tower.type,
        x: tower.x,
        y: tower.y - (tower.type === "trident" ? 18 : 10),
        target,
        damage: tower.damage,
        speed: tower.type === "trident" ? 700 : tower.type === "trap" ? 300 : 420,
        dead: false,
      });
    }
    tower.timer = tower.cooldown;
    tower.recoil = 0.18;
  }
}

function updateProjectiles(dt) {
  for (const projectile of game.projectiles) {
    if (projectile.type === "beam") {
      projectile.life -= dt;
      if (projectile.impactPosition) {
        addSplash(projectile.impactPosition.x, projectile.impactPosition.y, "#fff8aa");
        projectile.impactPosition = null;
      }
      continue;
    }
    if (projectile.dead) continue;
    const dx = projectile.target.x - projectile.x;
    const dy = projectile.target.y - projectile.y;
    const distance = Math.hypot(dx, dy);
    const hitRadius = projectile.type === "net" ? 14 : projectile.type === "trap" ? 16 : 18;
    if (distance < hitRadius) {
      projectile.target.takeDamage(projectile.damage);
      if (projectile.type === "net") {
        projectile.target.slowTimer = Math.max(projectile.target.slowTimer, 0.9);
      } else if (projectile.type === "trap" || projectile.type === "trident") {
        const radius = projectile.type === "trap" ? 48 : 58;
        const splashRatio = projectile.type === "trap" ? 0.35 : 0.25;
        for (const enemy of game.enemies) {
          if (enemy !== projectile.target &&
              Math.hypot(enemy.x - projectile.target.x, enemy.y - projectile.target.y) <= radius) {
            enemy.takeDamage(projectile.damage * splashRatio);
          }
        }
      }
      projectile.impactPosition = { x: projectile.target.x, y: projectile.target.y };
      projectile.dead = true;
      continue;
    }
    if (distance > 0) {
      projectile.x += (dx / distance) * projectile.speed * dt;
      projectile.y += (dy / distance) * projectile.speed * dt;
    }
  }
  game.projectiles = game.projectiles.filter(projectile =>
    projectile.type === "beam" ? projectile.life > 0 : !projectile.dead);
  for (const projectile of game.projectiles) {
    if (projectile.impactPosition) {
      addSplash(projectile.impactPosition.x, projectile.impactPosition.y,
        projectile.type === "trident" ? "#78cdff" : "#87ebff");
      projectile.impactPosition = null;
    }
  }
}

function updateEnemies(dt) {
  const survivors = [];
  const children = [];
  for (const enemy of game.enemies) {
    const escaped = enemy.update(dt);
    if (escaped) {
      game.health -= 1;
      addEffect("Health -1", enemy.x, enemy.y, COLORS.red);
      playSound("escape");
      if (game.health <= 0) {
        game.health = 0;
        setScreen("gameover", "Game over. Click to return to the title.");
        playSound("gameover");
      }
    } else if (enemy.health <= 0) {
      game.money += enemy.reward;
      registerCatch();
      children.push(...spawnChildEnemies(enemy));
      if (enemy.isBoss) {
        addEffect(`${enemy.bossName} defeated!`, enemy.x, enemy.y - 42, COLORS.gold, 1.5);
        addSplash(enemy.x, enemy.y, COLORS.gold, 72);
        addBubbleBurst(enemy.x, enemy.y, "#ffe691", 24);
        playSound("boss");
      } else {
        addEffect(`+$${enemy.reward}`, enemy.x, enemy.y, COLORS.gold);
        addSplash(enemy.x, enemy.y, "#aaf0ff");
        addBubbleBurst(enemy.x, enemy.y);
        playSound("catch");
      }
    } else {
      survivors.push(enemy);
    }
  }
  game.enemies = survivors.concat(children);
}

function update(dt) {
  if (game.state !== "playing" || game.paused) return;
  dt *= game.speed;
  game.animationTime += dt;
  game.bossWarningTimer = Math.max(0, game.bossWarningTimer - dt);
  if (game.roundActive && game.spawnQueue.length) {
    game.spawnTimer -= dt;
    if (game.spawnTimer <= 0) {
      spawnEnemy();
      game.spawnTimer = 0.75;
    }
  }
  updateTowers(dt);
  updateProjectiles(dt);
  updateEnemies(dt);

  if (game.roundActive && !game.spawnQueue.length && !game.enemies.length &&
      game.state === "playing") {
    game.roundActive = false;
    game.nextWave = buildWave(game.round + 1);
    game.highScore = Math.max(game.highScore, game.round);
    saveProgress();
    if (game.round >= 100) {
      setScreen("win", "You won! Click to return to the title.");
      playSound("win");
    }
  }

  for (const effect of game.effects) {
    effect.life -= dt;
    if (effect.kind === "text") effect.y -= 24 * dt;
    else if (effect.kind === "splash") {
      const progress = 1 - effect.life / effect.maxLife;
      effect.radius = 4 + (effect.maxRadius - 4) * progress;
    } else {
      effect.x += effect.vx * dt;
      effect.y += effect.vy * dt;
      effect.vy -= 34 * dt;
    }
  }
  game.effects = game.effects.filter(effect => effect.life > 0);
  game.noticeTimer = Math.max(0, game.noticeTimer - dt);
}

function routePointDistance(point, start, end) {
  const dx = end[0] - start[0];
  const dy = end[1] - start[1];
  const lengthSquared = dx * dx + dy * dy;
  if (!lengthSquared) return Math.hypot(point.x - start[0], point.y - start[1]);
  const t = Math.max(0, Math.min(1,
    ((point.x - start[0]) * dx + (point.y - start[1]) * dy) / lengthSquared));
  return Math.hypot(point.x - (start[0] + dx * t), point.y - (start[1] + dy * t));
}

function pointOnPath(point) {
  const route = routeForGame();
  for (let index = 0; index < route.length - 1; index += 1) {
    if (routePointDistance(point, route[index], route[index + 1]) < 48) return true;
  }
  return false;
}

function positionAvailable(point) {
  if (point.x < 0 || point.x >= SHOP_X || point.y < TOP_HEIGHT || point.y >= HEIGHT) return false;
  if (point.x >= 15 && point.x <= 415 && point.y >= 78 && point.y <= 266) return false;
  if (point.y >= 72 && point.y <= 140) return false;
  if (pointOnPath(point)) return false;
  return game.towers.every(tower => Math.hypot(point.x - tower.x, point.y - tower.y) > 50);
}

function advanceTutorial(step) {
  if (!game.showTutorial) return;
  game.tutorialStep = Math.max(game.tutorialStep, step);
  if (game.tutorialStep >= 4) game.showTutorial = false;
}

function handleGameClick(point) {
  const contains = (rect) =>
    point.x >= rect.x && point.x <= rect.x + rect.w &&
    point.y >= rect.y && point.y <= rect.y + rect.h;

  if (contains({ x: 20, y: 82, w: 190, h: 54 })) {
    startRound();
    return;
  }
  if (contains({ x: 820, y: 82, w: 150, h: 54 })) {
    game.paused = !game.paused;
    return;
  }
  if (contains({ x: 820, y: 20, w: 150, h: 54 })) {
    game.muted = !game.muted;
    if (!game.muted) playSound("purchase");
    return;
  }
  if (contains({ x: SHOP_X + 20, y: 554, w: 240, h: 48 })) {
    game.speed = game.speed === 3 ? 1 : game.speed + 1;
    return;
  }
  if (game.selectedTower && contains({ x: 220, y: 82, w: 190, h: 54 })) {
    const tower = game.selectedTower;
    if (game.money >= tower.upgradeCost) {
      game.money -= tower.upgradeCost;
      upgradeTower(tower);
      addEffect("Upgrade!", tower.x, tower.y - 36, COLORS.gold);
      advanceTutorial(4);
      playSound("upgrade");
    }
    return;
  }
  if (game.selectedTower && contains({ x: 590, y: 82, w: 210, h: 54 })) {
    game.selectedTower.upgradePath =
      game.selectedTower.upgradePath === "Power" ? "Rapid" : "Power";
    return;
  }
  if (game.selectedTower && contains({ x: 420, y: 82, w: 150, h: 54 })) {
    const tower = game.selectedTower;
    game.money += Math.floor((tower.cost + tower.spent) * 0.6);
    game.towers = game.towers.filter(item => item !== tower);
    game.selectedTower = null;
    playSound("sell");
    return;
  }

  if (point.x >= SHOP_X) {
    const cards = [
      { type: "net", rect: { x: 1020, y: 110, w: 260, h: 82 } },
      { type: "trap", rect: { x: 1020, y: 198, w: 260, h: 82 } },
      { type: "lighthouse", rect: { x: 1020, y: 286, w: 260, h: 82 } },
      { type: "trident", rect: { x: 1020, y: 374, w: 260, h: 82 } },
    ];
    const card = cards.find(item => contains(item.rect));
    if (card && game.money >= TOWER_SPECS[card.type].cost) {
      game.placementType = card.type;
      game.selectedTower = null;
      advanceTutorial(1);
    }
    return;
  }

  for (const tower of game.towers) {
    if (Math.hypot(point.x - tower.x, point.y - tower.y) < 30) {
      game.selectedTower = tower;
      game.placementType = null;
      advanceTutorial(3);
      return;
    }
  }

  if (game.placementType) {
    if (positionAvailable(point)) {
      const type = game.placementType;
      const tower = makeTower(point.x, point.y, type);
      game.towers.push(tower);
      game.money -= tower.cost;
      game.selectedTower = tower;
      game.placementType = null;
      advanceTutorial(2);
      addEffect("Tower placed", tower.x, tower.y - 35, COLORS.white);
      playSound("purchase");
    }
    return;
  }
  game.selectedTower = null;
}

function unlockMap(index) {
  return game.highScore >= MAP_UNLOCK_ROUNDS[index];
}

function pointerPosition(event) {
  const rect = canvas.getBoundingClientRect();
  return {
    x: (event.clientX - rect.left) * WIDTH / rect.width,
    y: (event.clientY - rect.top) * HEIGHT / rect.height,
  };
}

function handlePointerDown(event) {
  event.preventDefault();
  const point = pointerPosition(event);
  game.pointer = point;
  if (game.state === "title") {
    const difficulties = ["Easy", "Normal", "Hard"];
    for (let index = 0; index < difficulties.length; index += 1) {
      const rect = { x: 40 + index * 150, y: 330, w: 140, h: 44 };
      if (point.x >= rect.x && point.x <= rect.x + rect.w &&
          point.y >= rect.y && point.y <= rect.y + rect.h) {
        game.difficulty = difficulties[index];
        return;
      }
    }
    for (let index = 0; index < MAP_NAMES.length; index += 1) {
      const rect = {
        x: 290 + (index % 4) * 175,
        y: 520 + Math.floor(index / 4) * 74,
        w: 150,
        h: 54,
      };
      if (point.x >= rect.x && point.x <= rect.x + rect.w &&
          point.y >= rect.y && point.y <= rect.y + rect.h) {
        if (unlockMap(index)) game.mapIndex = index;
        return;
      }
    }
    if (point.x >= 660 && point.x <= 910 && point.y >= 400 && point.y <= 464) {
      setScreen("dock", "Harbor Dock. Tower workshop and collection.");
      return;
    }
    if (point.x >= 370 && point.x <= 620 && point.y >= 400 && point.y <= 464) {
      resetRun();
      setScreen("playing", "Game started. Place a tower and start the round.");
    }
    return;
  }

  if (game.state === "dock") {
    if (point.x >= 30 && point.x <= 210 && point.y >= 28 && point.y <= 80) {
      setScreen("title", "Main menu.");
    }
    return;
  }

  if (game.state === "gameover" || game.state === "win") {
    game.highScore = Math.max(game.highScore, game.round);
    saveProgress();
    resetRun();
    setScreen("title", "Main menu.");
    return;
  }
  if (game.state === "playing") handleGameClick(point);
}

canvas.addEventListener("pointermove", event => {
  game.pointer = pointerPosition(event);
});
canvas.addEventListener("pointerdown", event => {
  if (event.button === 2) {
    game.placementType = null;
    return;
  }
  if (event.button !== 0) return;
  if (!game.audioStarted) {
    game.audioStarted = true;
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (AudioContextClass) {
      try {
        game.audioContext = new AudioContextClass();
      } catch (error) {
        console.warn("Browser audio could not start:", error);
      }
    }
    if (game.audioContext) {
      const melody = [220, 246.94, 293.66, 329.63, 293.66, 246.94, 220, 196];
      let note = 0;
      game.musicTimer = window.setInterval(() => {
        if (!game.muted) playTone(melody[note++ % melody.length], 0.19, 0.012);
      }, 260);
    }
  }
  handlePointerDown(event);
});
canvas.addEventListener("contextmenu", event => event.preventDefault());

window.addEventListener("keydown", event => {
  if (event.key === "Escape") {
    if (game.state === "dock") setScreen("title", "Main menu.");
    else game.placementType = null;
    return;
  }
  if (event.key.toLowerCase() === "p" && game.state === "playing") {
    game.paused = !game.paused;
  } else if (event.key.toLowerCase() === "m") {
    game.muted = !game.muted;
  } else if (event.key === "F11") {
    event.preventDefault();
    if (!document.fullscreenElement) {
      canvas.requestFullscreen?.().catch(error => console.warn("Fullscreen unavailable:", error));
    } else {
      document.exitFullscreen?.().catch(error => console.warn("Could not leave fullscreen:", error));
    }
  } else if (["1", "2", "3"].includes(event.key)) {
    game.speed = Number(event.key);
  }
});

function drawWater() {
  ctx.fillStyle = COLORS.ocean;
  ctx.fillRect(0, 0, PLAY_WIDTH, HEIGHT);
  ctx.fillStyle = COLORS.sky;
  ctx.fillRect(0, 0, PLAY_WIDTH, TOP_HEIGHT);
  ctx.strokeStyle = "rgba(185, 241, 255, 0.16)";
  ctx.lineWidth = 2;
  for (let row = 0; row < 14; row += 1) {
    const y = 95 + row * 48;
    ctx.beginPath();
    for (let x = 0; x <= PLAY_WIDTH; x += 16) {
      const waveY = y + Math.sin(x * 0.018 + game.animationTime * 1.4 + row) * 4;
      if (x === 0) ctx.moveTo(x, waveY);
      else ctx.lineTo(x, waveY);
    }
    ctx.stroke();
  }
  for (let index = 0; index < 12; index += 1) {
    const x = (index * 97 + game.animationTime * 12) % PLAY_WIDTH;
    const y = (index * 73 + Math.sin(game.animationTime + index) * 18) % HEIGHT;
    ctx.beginPath();
    ctx.arc(x, y, 2 + (index % 3), 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(225, 250, 255, 0.5)";
    ctx.stroke();
  }
}

function drawRoute() {
  drawWater();
  const route = routeForGame();
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.beginPath();
  route.forEach(([x, y], index) => {
    if (index === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.strokeStyle = "#8c673f";
  ctx.lineWidth = 78;
  ctx.stroke();
  ctx.strokeStyle = COLORS.path;
  ctx.lineWidth = 64;
  ctx.stroke();
  ctx.setLineDash([12, 17]);
  ctx.strokeStyle = "rgba(255, 241, 199, 0.55)";
  ctx.lineWidth = 3;
  ctx.stroke();
  ctx.setLineDash([]);
}

function drawHud() {
  roundedRect(10, 8, 980, 58, 12, "#1c5470", COLORS.ink, 2);
  drawText(`Money: $${Math.floor(game.money)}`, 25, 31, 19, COLORS.gold);
  drawText(`Health: ${game.health}`, 240, 31, 19, COLORS.white);
  drawText(`Round: ${game.round}`, 430, 31, 19, COLORS.white);
  drawText(`Next: ${waveSummary()}`, 550, 27, 14, COLORS.white, "left", 700, 425);
  if ((game.round + 1) % 10 === 0) {
    drawText(`BOSS: ${bossNameForRound(game.round + 1)}`, 550, 51, 14, COLORS.gold);
  } else {
    drawText(`Map ${game.mapIndex + 1}`, 550, 51, 14, COLORS.white);
  }
}

function drawShop() {
  ctx.fillStyle = COLORS.shop;
  ctx.fillRect(SHOP_X, 0, WIDTH - SHOP_X, HEIGHT);
  ctx.fillStyle = COLORS.ink;
  ctx.fillRect(SHOP_X, 0, 4, HEIGHT);
  drawText("SHOP", SHOP_X + 20, 99, 24, COLORS.white);
  const cards = [
    { type: "net", y: 110, color: "#2e5d76", icon: "#46b4ca" },
    { type: "trap", y: 198, color: "#5c4560", icon: "#afb4b9" },
    { type: "lighthouse", y: 286, color: "#ffcd52", icon: "#fff8aa" },
    { type: "trident", y: 374, color: "#ffd75a", icon: "#235f99" },
  ];
  for (const card of cards) {
    const spec = TOWER_SPECS[card.type];
    const affordable = game.money >= spec.cost;
    roundedRect(SHOP_X + 20, card.y, 260, 82, 14,
      affordable ? card.color : "#465760", COLORS.ink, 3);
    ctx.fillStyle = "#7d5232";
    circle(SHOP_X + 65, card.y + 42, 21);
    ctx.fillStyle = card.icon;
    circle(SHOP_X + 65, card.y + 34, 11);
    drawText(spec.name, SHOP_X + 100, card.y + 24, 17, card.type === "net" || card.type === "trap" ? COLORS.white : COLORS.ink);
    drawText(`$${spec.cost}`, SHOP_X + 100, card.y + 49, 16, affordable ? COLORS.gold : "#aebac0");
    drawText(spec.detail, SHOP_X + 100, card.y + 68, 12, card.type === "net" || card.type === "trap" ? COLORS.white : COLORS.ink);
  }

  roundedRect(1020, 472, 260, 92, 12, "#17304a", COLORS.ink, 2);
  const today = game.dailyDate === todayString() ? game.dailyCatches : 0;
  drawText(`Today's catches: ${today}`, 1040, 500, 14, "#bedce6");
  drawText(`Achievements: ${game.achievements.size}/3`, 1040, 526, 14, "#bedce6");
  drawButton(1020, 554, 240, 48, `Speed: ${game.speed}x`, true, COLORS.buttonDark, 16);
}

function drawPlayControls() {
  drawButton(20, 82, 190, 54, "Start Round", !game.roundActive, COLORS.button, 16);
  drawButton(220, 82, 190, 54,
    game.selectedTower ? `Upgrade: ${game.selectedTower.upgradeCost}` : "Upgrade",
    !!game.selectedTower && game.money >= game.selectedTower.upgradeCost, COLORS.button, 16);
  drawButton(420, 82, 150, 54, "Sell", !!game.selectedTower, COLORS.button, 16);
  drawButton(590, 82, 210, 54,
    game.selectedTower ? `Path: ${game.selectedTower.upgradePath}` : "Choose Path",
    !!game.selectedTower, COLORS.button, 16);
  drawButton(820, 82, 150, 54, game.paused ? "Resume" : "Pause", true, COLORS.button, 16);
  drawButton(820, 20, 150, 54, game.muted ? "Unmute" : "Mute", true, COLORS.button, 16);

  roundedRect(20, 140, 390, 120, 14, "#17304a", COLORS.ink, 3);
  drawText("Tower Stats", 38, 169, 21, COLORS.white);
  if (!game.selectedTower) {
    drawText("Click a tower to inspect", 38, 198, 15, "#bedce6");
    return;
  }
  const tower = game.selectedTower;
  drawText(`Level: ${tower.level}    Damage: ${Math.floor(tower.damage)}`,
    38, 198, 15, COLORS.white);
  drawText(`Range: ${Math.floor(tower.range)}    Fire rate: ${(1 / tower.cooldown).toFixed(1)}/sec`,
    38, 224, 15, COLORS.white);
}

function drawProjectile(projectile) {
  if (projectile.type === "beam") {
    ctx.strokeStyle = "#fff8aa";
    ctx.lineWidth = 5;
    line(projectile.x, projectile.y, projectile.target.x, projectile.target.y);
    return;
  }
  ctx.fillStyle = projectile.type === "trident" ? "#dcf5ff" : "#cdf8ff";
  circle(projectile.x, projectile.y, projectile.type === "trident" ? 7 : 6);
  ctx.strokeStyle = projectile.type === "trident" ? COLORS.gold : "#3775b4";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(projectile.x, projectile.y, 8, 0, Math.PI * 2);
  ctx.stroke();
}

function drawEffects() {
  for (const effect of game.effects) {
    const fade = Math.max(0, Math.min(1, effect.life / effect.maxLife));
    if (effect.kind === "splash") {
      ctx.beginPath();
      ctx.arc(effect.x, effect.y, Math.max(1, effect.radius), 0, Math.PI * 2);
      ctx.strokeStyle = effect.color;
      ctx.lineWidth = Math.max(1, 5 * fade);
      ctx.stroke();
    } else if (effect.kind === "bubble") {
      ctx.beginPath();
      ctx.arc(effect.x, effect.y, Math.max(1, effect.radius), 0, Math.PI * 2);
      ctx.strokeStyle = effect.color;
      ctx.globalAlpha = fade;
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.globalAlpha = 1;
    } else {
      ctx.globalAlpha = fade;
      drawText(effect.text, effect.x, effect.y, 15, effect.color, "center");
      ctx.globalAlpha = 1;
    }
  }
}

function drawTutorial() {
  if (!game.showTutorial || game.tutorialStep >= 4) return;
  const steps = [
    "1. Buy a tower from the shop and place it beside the route.",
    "2. Click Start Round when you're ready.",
    "3. Click a placed tower to inspect it.",
    "4. Choose an upgrade path and upgrade your tower.",
  ];
  roundedRect(235, 614, 650, 42, 10, "rgba(24, 50, 78, 0.85)");
  drawText(steps[Math.min(game.tutorialStep, steps.length - 1)], 560, 641, 15, COLORS.white, "center");
}

function drawBossWarning() {
  if (game.state !== "playing" || game.bossWarningTimer <= 0) return;
  roundedRect(230, 280, 540, 58, 12, "#5f232d", COLORS.gold, 3);
  drawText(`BOSS INCOMING: ${game.bossWarningText}`, 500, 316, 23, COLORS.white, "center");
}

function drawGameBoard() {
  drawRoute();
  drawHud();
  ctx.save();
  ctx.beginPath();
  ctx.rect(0, 140, PLAY_WIDTH, HEIGHT - 140);
  ctx.clip();
  for (const tower of game.towers) drawTower(tower, tower === game.selectedTower);
  for (const projectile of game.projectiles) drawProjectile(projectile);
  for (const enemy of game.enemies) enemy.draw();
  ctx.restore();
  drawShop();
  drawPlayControls();
  drawTutorial();

  if (game.placementType) {
    const ranges = { net: 115, trap: 82, lighthouse: 180, trident: 220 };
    const point = game.pointer;
    const valid = positionAvailable(point);
    ctx.beginPath();
    ctx.arc(point.x, point.y, ranges[game.placementType], 0, Math.PI * 2);
    ctx.strokeStyle = "#aae1ff";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(point.x, point.y, 24, 0, Math.PI * 2);
    ctx.strokeStyle = valid ? COLORS.green : COLORS.red;
    ctx.lineWidth = 3;
    ctx.stroke();
  }

  if (game.paused && game.state === "playing") {
    ctx.fillStyle = "rgba(10, 30, 50, 0.58)";
    ctx.fillRect(0, 0, PLAY_WIDTH, HEIGHT);
    drawText("Paused", PLAY_WIDTH / 2, 340, 52, COLORS.white, "center");
  }
  drawBossWarning();
  drawEffects();
  if (game.noticeTimer > 0) {
    roundedRect(300, 20, 500, 42, 10, "#5f232d", COLORS.gold, 2);
    drawText(game.notice, 550, 48, 14, COLORS.white, "center");
  }
  if (game.state === "gameover" || game.state === "win") {
    ctx.fillStyle = "rgba(10, 35, 55, 0.82)";
    ctx.fillRect(0, 0, WIDTH, HEIGHT);
    drawText(game.state === "win" ? "You Win!" : "Game Over",
      WIDTH / 2, 300, 58, game.state === "win" ? COLORS.gold : COLORS.red, "center");
    drawText(`You reached round ${game.round}`, WIDTH / 2, 355, 22, COLORS.white, "center");
    drawText("Click to return to the title", WIDTH / 2, 410, 20, COLORS.gold, "center");
  }
}

function drawTitle() {
  ctx.fillStyle = COLORS.sky;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  ctx.fillStyle = COLORS.gold;
  circle(1100, 120, 58);
  ctx.fillStyle = COLORS.ocean;
  ctx.fillRect(0, 520, WIDTH, 200);
  drawText("Shark TD", WIDTH / 2 + 3, 227, 56, "#144866", "center");
  drawText("Shark TD", WIDTH / 2, 220, 56, COLORS.white, "center");
  drawText("Defend the harbor with net towers!", WIDTH / 2, 290, 22, COLORS.ink, "center");

  ctx.fillStyle = "#64739b";
  circle(190, 590, 48);
  polygon([[145, 590], [85, 550], [95, 620]]);
  polygon([[170, 550], [145, 500], [205, 545]]);
  drawButton(370, 400, 250, 64, "Click to Play", true, COLORS.button, 20);
  drawButton(660, 400, 250, 64, "Visit the Dock", true, COLORS.buttonDark, 20);
  drawText("Browse towers and track your harbor collection", WIDTH / 2, 492, 15, COLORS.ink, "center");

  drawText(`Best round: ${game.highScore}`, WIDTH - 24, 340, 16, COLORS.ink, "right");
  ["Easy", "Normal", "Hard"].forEach((name, index) => {
    const x = 40 + index * 150;
    roundedRect(x, 330, 140, 44, 10,
      game.difficulty === name ? COLORS.gold : "#377891", COLORS.ink, 3);
    drawText(name, x + 70, 358, 17,
      game.difficulty === name ? COLORS.ink : COLORS.white, "center");
  });

  MAP_NAMES.forEach((name, index) => {
    const column = index % 4;
    const row = Math.floor(index / 4);
    const x = 290 + column * 175;
    const y = 520 + row * 74;
    const unlocked = unlockMap(index);
    const label = unlocked ? name : `${name} (R${MAP_UNLOCK_ROUNDS[index]})`;
    roundedRect(x, y, 150, 54, 10,
      index === game.mapIndex ? COLORS.gold : unlocked ? "#377891" : "#414b52",
      COLORS.ink, 3);
    drawText(label, x + 75, y + 33, 14,
      index === game.mapIndex ? COLORS.ink : COLORS.white, "center");
  });
}

function drawDock() {
  ctx.fillStyle = COLORS.sky;
  ctx.fillRect(0, 0, WIDTH, HEIGHT);
  ctx.fillStyle = COLORS.ocean;
  ctx.fillRect(0, 420, WIDTH, HEIGHT - 420);
  ctx.fillStyle = COLORS.sand;
  ctx.fillRect(0, 412, WIDTH, 18);
  drawText("Harbor Dock", WIDTH / 2, 62, 46, COLORS.white, "center");
  drawText("Tower workshop and collection", WIDTH / 2, 96, 17, COLORS.ink, "center");
  drawButton(30, 28, 180, 52, "Back to Menu", true, COLORS.button, 16);

  const specs = [
    ["Net Tower", "$50", "Damage 12 | Range 115 | Fire 1.3/sec",
      "Fast shots briefly slow targets.", "#2c7091", "NET"],
    ["Trap Tower", "$100", "Damage 22 | Range 82 | Fire 0.9/sec",
      "Short range with heavy splash damage.", "#624967", "TRAP"],
    ["Lighthouse", "$500", "Range 180 | Fire 1.1/sec",
      "Deals 65 damage to ships; 4 to other enemies.", "#ffcd52", "LIGHT"],
    ["Trident Cannon", "$2500", "Damage 220 | Range 220 | Fire 1.8/sec",
      "Powerful hit that splashes nearby enemies.", "#235f99", "TRIDENT"],
  ];
  specs.forEach(([name, cost, stats, role, color, badge], index) => {
    const x = 35 + (index % 2) * 610;
    const y = 116 + Math.floor(index / 2) * 145;
    roundedRect(x, y, 590, 134, 14, "#f5fafc", color, 4);
    roundedRect(x + 16, y + 16, 110, 102, 12, color);
    drawText(badge, x + 71, y + 73, 16, COLORS.white, "center");
    drawText(name, x + 145, y + 35, 23, COLORS.ink);
    drawText(`Cost: ${cost}`, x + 570, y + 34, 16, COLORS.ink, "right");
    drawText(stats, x + 145, y + 63, 15, COLORS.ink);
    drawText(role, x + 145, y + 88, 14, COLORS.ink);
    drawText("Upgrade paths: Power (damage) or Rapid (fire rate)",
      x + 145, y + 114, 13, "#375f73");
  });

  roundedRect(35, 420, 330, 270, 14, COLORS.shop, COLORS.ink, 3);
  drawText("Collection", 55, 458, 24, COLORS.white);
  const today = game.dailyDate === todayString() ? game.dailyCatches : 0;
  const metrics = [
    `Total catches: ${game.catchTotal}`,
    `Best round: ${game.highScore}`,
    `Today's catches: ${today}`,
    `Achievements: ${game.achievements.size}/3`,
    `Maps unlocked: ${MAP_NAMES.filter((_, index) => unlockMap(index)).length}/8`,
  ];
  metrics.forEach((text, index) => drawText(text, 55, 500 + index * 34, 16, COLORS.white));

  roundedRect(385, 420, 860, 270, 14, "#f5fafc", COLORS.ink, 3);
  drawText("Achievements", 410, 458, 23, COLORS.ink);
  ["Net Rookie", "Shark Hunter", "Ocean Defender"].forEach((name, index) => {
    const unlocked = game.achievements.has(name);
    drawText(`${name} - ${unlocked ? "Unlocked" : "Locked"}`,
      410, 500 + index * 34, 16, unlocked ? "#25765b" : "#697882");
  });
  drawText("Maps", 820, 458, 23, COLORS.ink);
  MAP_NAMES.forEach((name, index) => {
    const column = Math.floor(index / 4);
    const row = index % 4;
    const status = unlockMap(index) ? "Ready" : `Round ${MAP_UNLOCK_ROUNDS[index]}`;
    drawText(`${name} - ${status}`, 820 + column * 205, 500 + row * 42, 14,
      unlockMap(index) ? "#25765b" : "#697882");
  });
}

function draw() {
  if (game.state === "title") drawTitle();
  else if (game.state === "dock") drawDock();
  else drawGameBoard();
  canvas.setAttribute("aria-label", `Shark TD ${game.state} screen`);
}

function frame(timestamp) {
  const previous = game.previousFrame || timestamp;
  const dt = Math.min((timestamp - previous) / 1000, 0.05);
  game.previousFrame = timestamp;
  update(dt);
  draw();
  window.requestAnimationFrame(frame);
}

resetRun();
setScreen("title", "Shark TD title screen. Choose a map and difficulty, then play or visit the Dock.");
window.requestAnimationFrame(frame);

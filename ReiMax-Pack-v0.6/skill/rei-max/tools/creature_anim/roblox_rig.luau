-- Rei Max creature rig builder for Roblox Studio (run through MCP execute_luau, Edit data model).
-- Prepend <model>_rigdata.lua (PIVOTS, ROOT; PAL/COLOURS only for exports without the colour in the name) and set MODEL_NAME, STUD_IMAGE, ANIMS before this.
-- Builds: colours from the source, a stud SurfaceAppearance on every part (one shared tile, tinted with the part
-- colour), an anchored invisible RootPart (PrimaryPart), one invisible 'J_<joint>' part per joint on a Motor6D at its
-- pivot (Part0 RootPart, C1 identity), every MeshPart welded to its joint (unanchored, massless, no collision),
-- AnimationController + Animator, and an 'Animations' folder of Animation objects (ANIMS: name -> asset id).
-- The joint of a part is the first half of its wrapper model's name: '<joint>__<part>'.
local m = workspace:FindFirstChild(MODEL_NAME)
assert(m, "model not found: " .. MODEL_NAME)
local colourOf = {}
for i, names in COLOURS do
	local c = Color3.fromHex(PAL[i])
	for n in string.gmatch(names, "[^|]+") do colourOf[n] = c end
end
local old = m:FindFirstChild("RootPart")
if old then old:Destroy() end
local root = Instance.new("Part")
root.Name, root.Size, root.Transparency = "RootPart", Vector3.new(1, 1, 1), 1
root.Anchored, root.CanCollide, root.CanQuery, root.CanTouch = true, false, false, false
root.CFrame = CFrame.new(ROOT)
root.Parent = m
m.PrimaryPart = root
local joints = {}
for name, pivot in PIVOTS do
	local j = Instance.new("Part")
	j.Name, j.Size, j.Transparency = "J_" .. name, Vector3.new(0.2, 0.2, 0.2), 1
	j.Anchored, j.CanCollide, j.CanQuery, j.CanTouch, j.Massless = false, false, false, false, true
	j.CFrame = CFrame.new(pivot)
	j.Parent = m
	local motor = Instance.new("Motor6D")
	motor.Name, motor.Part0, motor.Part1 = "J_" .. name, root, j
	motor.C0 = root.CFrame:ToObjectSpace(CFrame.new(pivot))
	motor.C1 = CFrame.new()
	motor.Parent = root
	joints[name] = j
end
local count, missing = 0, {}
for _, d in m:GetDescendants() do
	if d:IsA("MeshPart") then
		local wrapper = d.Parent.Name
		local jointName = string.match(wrapper, "^(.-)__")
		local j = jointName and joints[jointName]
		if j then
			d.Anchored, d.CanCollide, d.Massless = false, false, true
			local hex = string.match(wrapper, "^.-__(%x%x%x%x%x%x)__")   -- colour carried in the name
			if hex then d.Color = Color3.fromHex(hex) elseif colourOf[wrapper] then d.Color = colourOf[wrapper] end
			local sa = d:FindFirstChildWhichIsA("SurfaceAppearance") or Instance.new("SurfaceAppearance")
			sa.ColorMap = STUD_IMAGE
			sa.Color = d.Color
			sa.Parent = d
			local w = Instance.new("WeldConstraint")
			w.Part0, w.Part1 = j, d
			w.Parent = d
			count += 1
		else
			table.insert(missing, wrapper)
		end
	end
end
local ac = m:FindFirstChildOfClass("AnimationController") or Instance.new("AnimationController")
ac.Parent = m
if not ac:FindFirstChildOfClass("Animator") then Instance.new("Animator").Parent = ac end
local folder = m:FindFirstChild("Animations") or Instance.new("Folder")
folder.Name, folder.Parent = "Animations", m
for name, id in ANIMS do
	local a = folder:FindFirstChild(name) or Instance.new("Animation")
	a.Name, a.AnimationId, a.Parent = name, "rbxassetid://" .. id, folder
end
game:GetService("ChangeHistoryService"):SetWaypoint("Rig " .. MODEL_NAME)
return { welded = count, missing = missing, joints = #root:GetChildren() }

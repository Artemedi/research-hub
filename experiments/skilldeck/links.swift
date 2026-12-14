struct AgentType {
    let skillsDirectoryURL: URL
}
let fm = FileManager.default
for i in 0..<12 {
    let root = URL(fileURLWithPath: "/tmp/lab-\(i)")
    let src = root.appendingPathComponent("source/test")
    let agent = AgentType(skillsDirectoryURL: root.appendingPathComponent("skills"))
    let link = agent.skillsDirectoryURL.appendingPathComponent("test")
    try fm.createDirectory(at: src, withIntermediateDirectories: true)
    try SymlinkManager.createSymlink(from: src, to: agent)
    precondition(SymlinkManager.isSymlink(at: link))
    precondition(SymlinkManager.resolveSymlink(at: link).path == src.path)
    do {
        try SymlinkManager.createSymlink(from: src, to: agent)
        fatalError("accepted duplicate")
    } catch SymlinkManager.SymlinkError.targetAlreadyExists(_) {}
    try SymlinkManager.removeSymlink(skillName: "test", from: agent)
    precondition(!SymlinkManager.isSymlink(at: link) && fm.fileExists(atPath: src.path))
    try fm.createDirectory(at: link, withIntermediateDirectories: false)
    let marker = link.appendingPathComponent("marker")
    try Data([42]).write(to: marker)
    do {
        try SymlinkManager.createSymlink(from: src, to: agent)
        fatalError("accepted real directory")
    } catch SymlinkManager.SymlinkError.targetAlreadyExists(_) {}
    try SymlinkManager.removeSymlink(skillName: "test", from: agent)
    let contents = try Data(contentsOf: marker)
    precondition(contents == Data([42]))
}
print("EVIDENCE LINKS cycles=12 conflicts=24 retained=12")

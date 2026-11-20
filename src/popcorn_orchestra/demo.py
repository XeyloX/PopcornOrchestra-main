"""A compact Panda3D + Bullet rigid-body validation scene.

This is an environment smoke demo, not the popcorn simulation.
"""

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from panda3d.bullet import BulletBoxShape, BulletRigidBodyNode, BulletSphereShape, BulletWorld
from panda3d.core import (
    AmbientLight,
    CardMaker,
    ClockObject,
    DirectionalLight,
    TextNode,
    Vec3,
    Vec4,
    WindowProperties,
)


class BulletSmokeDemo(ShowBase):
    """Show dynamic Bullet spheres falling, colliding, and bouncing."""

    def __init__(self):
        super().__init__()
        self.disableMouse()

        properties = WindowProperties()
        properties.setTitle("Popcorn Orchestra | Panda3D + Bullet smoke demo")
        properties.setSize(1100, 760)
        self.win.requestProperties(properties)
        self.setBackgroundColor(0.035, 0.05, 0.075, 1)

        self.world = BulletWorld()
        self.world.setGravity(Vec3(0, 0, -9.81))
        self.clock = ClockObject.getGlobalClock()

        self._setup_lighting()
        self._create_ground()
        self.body_count = self._create_bodies()
        self._setup_camera()
        self._setup_hud()

        self.taskMgr.add(self._step_physics, "step-bullet-physics")

    def _setup_lighting(self):
        ambient = AmbientLight("ambient")
        ambient.setColor(Vec4(0.48, 0.50, 0.58, 1))
        self.render.setLight(self.render.attachNewNode(ambient))

        key = DirectionalLight("key-light")
        key.setColor(Vec4(0.95, 0.91, 0.83, 1))
        key.setDirection(Vec3(-3, -5, -8))
        self.render.setLight(self.render.attachNewNode(key))

    def _create_ground(self):
        half_width = 9.0
        half_depth = 9.0
        half_thickness = 0.25

        body = BulletRigidBodyNode("ground")
        body.addShape(BulletBoxShape(Vec3(half_width, half_depth, half_thickness)))
        body.setFriction(0.95)
        body.setRestitution(0.10)
        ground = self.render.attachNewNode(body)
        ground.setPos(0, 0, -0.30)
        self.world.attachRigidBody(body)

        # Use a plain, untextured card for the visible top surface. It lies in
        # the XY plane at the exact top of Bullet's ground collision box.
        maker = CardMaker("ground-visual")
        maker.setFrame(-half_width, half_width, -half_depth, half_depth)
        visual = self.render.attachNewNode(maker.generate())
        visual.setP(-90)
        visual.setZ(-0.049)
        visual.setColor(0.17, 0.21, 0.29, 1)
        visual.setTextureOff(1)

    def _create_bodies(self):
        # Three staggered layers of 12 spheres create a small collision cascade.
        palette = (
            (0.96, 0.39, 0.25, 1),
            (0.98, 0.68, 0.29, 1),
            (0.34, 0.72, 0.82, 1),
        )
        radius = 0.34
        spacing = 0.69
        count = 0

        for layer in range(3):
            for index in range(12):
                row, column = divmod(index, 4)
                x = (column - 1.5) * spacing + (layer % 2) * (spacing / 2)
                y = (row - 1.0) * spacing + ((layer + 1) % 2) * (spacing / 2)
                z = 0.98 + layer * spacing

                body = BulletRigidBodyNode(f"sphere-{layer}-{index}")
                body.addShape(BulletSphereShape(radius))
                body.setMass(1.0)
                body.setFriction(0.95)
                body.setRestitution(0.22)
                body.setLinearDamping(0.42)
                body.setAngularDamping(0.42)

                node = self.render.attachNewNode(body)
                node.setPos(x, y, z)
                self.world.attachRigidBody(body)

                visual = self.loader.loadModel("models/misc/sphere")
                visual.reparentTo(node)
                visual.setScale(radius)
                visual.setColor(*palette[layer])
                count += 1

        return count

    def _setup_camera(self):
        self.camera.setPos(8, -11, 8.5)
        self.camera.lookAt(0, 0, 2.0)
        self.camLens.setFov(47)
        self.camLens.setNearFar(0.1, 150)

    def _setup_hud(self):
        OnscreenText(
            text="PANDA3D  /  BULLET PHYSICS",
            parent=self.a2dTopLeft,
            pos=(0.06, -0.07),
            scale=0.050,
            fg=(0.93, 0.96, 1, 1),
            align=TextNode.ALeft,
            mayChange=False,
        )
        OnscreenText(
            text=f"{self.body_count} dynamic spheres   |   gravity 9.81 m/s^2   |   collisions + bounce",
            parent=self.a2dTopLeft,
            pos=(0.06, -0.125),
            scale=0.033,
            fg=(0.70, 0.77, 0.88, 1),
            align=TextNode.ALeft,
            mayChange=False,
        )

    def _step_physics(self, task):
        # A fixed 1/120 s simulation step improves stability across frame rates.
        dt = min(self.clock.getDt(), 0.05)
        self.world.doPhysics(dt, 8, 1.0 / 120.0)
        return task.cont


if __name__ == "__main__":
    BulletSmokeDemo().run()




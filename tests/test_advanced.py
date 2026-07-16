from pydi_core import PyDI, ServiceFactory


def test_singleton_with_dependencies():
    """Test singleton with dependencies keeps same instances."""
    class ServiceA:
        def __init__(self):
            self.value = 42

    class ServiceB:
        def __init__(self, service_a: ServiceA):
            self.service_a = service_a

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceB, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()

    b1 = pydi.get_service(ServiceB)
    b2 = pydi.get_service(ServiceB)

    # Different ServiceB instances
    assert b1 is not b2
    # But same ServiceA instance
    assert b1.service_a is b2.service_a
    # Verify state is preserved
    b1.service_a.value = 100
    assert b2.service_a.value == 100


def test_transient_with_dependencies():
    """Test transient services always create new instances."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self):
            pass

    class ServiceC:
        def __init__(self, service_a: ServiceA, service_b: ServiceB):
            self.service_a = service_a
            self.service_b = service_b

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_TRANSIENT)
    pydi.register_service(ServiceB, PyDI.LIFETIME_TRANSIENT)
    pydi.register_service(ServiceC, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()

    c1 = pydi.get_service(ServiceC)
    c2 = pydi.get_service(ServiceC)

    assert c1 is not c2
    assert c1.service_a is not c2.service_a
    assert c1.service_b is not c2.service_b


def test_mixed_lifetimes():
    """Test mixing different lifetime services."""
    class SingletonService:
        def __init__(self):
            self.counter = 0

    class ScopedService:
        def __init__(self, singleton: SingletonService):
            self.singleton = singleton

    class TransientService:
        def __init__(self, singleton: SingletonService, scoped: ScopedService):
            self.singleton = singleton
            self.scoped = scoped

    pydi = PyDI()
    pydi.register_service(SingletonService, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ScopedService, PyDI.LIFETIME_SCOPED)
    pydi.register_service(TransientService, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()

    t1 = pydi.get_service(TransientService)
    t2 = pydi.get_service(TransientService)

    # Singleton is always the same
    assert t1.singleton is t2.singleton
    # Scoped is different between get_service calls
    assert t1.scoped is not t2.scoped
    # Transient is different
    assert t1 is not t2


def test_factory_with_transient_creates_new_instances():
    """Test that factories create new instances for transient services."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()

    factory = pydi._PyDI__get_factory(ServiceA)  # type: ignore
    a1 = factory.create_instance()
    a2 = factory.create_instance()

    assert a1 is not a2


def test_factory_with_singleton_returns_same_instance():
    """Test that factories return same instance for singleton services."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.finalize()

    factory = pydi._PyDI__get_factory(ServiceA)  # type: ignore
    a1 = factory.create_instance()
    a2 = factory.create_instance()

    assert a1 is a2


def test_multiple_finalize_calls_idempotent():
    """Test that multiple finalize calls don't cause issues."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)

    pydi.finalize()
    pydi.finalize()  # Should not raise
    pydi.finalize()  # Should not raise

    assert pydi.finalized


def test_complex_dependency_graph():
    """Test a complex dependency graph with multiple levels."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self):
            pass

    class ServiceC:
        def __init__(self, service_a: ServiceA):
            self.service_a = service_a

    class ServiceD:
        def __init__(self, service_b: ServiceB):
            self.service_b = service_b

    class ServiceE:
        def __init__(self, service_c: ServiceC, service_d: ServiceD):
            self.service_c = service_c
            self.service_d = service_d

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceB, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceC, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceD, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceE, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()

    e = pydi.get_service(ServiceE)
    assert isinstance(e.service_c.service_a, ServiceA)
    assert isinstance(e.service_d.service_b, ServiceB)


def test_service_with_multiple_factory_dependencies():
    """Test service with multiple factory dependencies."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self):
            pass

    class ServiceC:
        def __init__(
            self,
            factory_a: ServiceFactory[ServiceA],
            factory_b: ServiceFactory[ServiceB]
        ):
            self.factory_a = factory_a
            self.factory_b = factory_b

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_TRANSIENT)
    pydi.register_service(ServiceB, PyDI.LIFETIME_TRANSIENT)
    pydi.register_service(ServiceC, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()

    c = pydi.get_service(ServiceC)
    a1 = c.factory_a.create_instance()
    a2 = c.factory_a.create_instance()
    b1 = c.factory_b.create_instance()

    assert isinstance(a1, ServiceA)
    assert isinstance(a2, ServiceA)
    assert isinstance(b1, ServiceB)
    assert a1 is not a2


def test_mixed_factory_and_regular_dependencies():
    """Test service with both factory and regular dependencies."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self):
            pass

    class ServiceC:
        def __init__(
            self,
            service_a: ServiceA,
            factory_b: ServiceFactory[ServiceB]
        ):
            self.service_a = service_a
            self.factory_b = factory_b

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceB, PyDI.LIFETIME_TRANSIENT)
    pydi.register_service(ServiceC, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()

    c1 = pydi.get_service(ServiceC)
    c2 = pydi.get_service(ServiceC)

    # Regular dependency is singleton
    assert c1.service_a is c2.service_a
    # Factory can create multiple instances
    b1 = c1.factory_b.create_instance()
    b2 = c1.factory_b.create_instance()
    assert b1 is not b2

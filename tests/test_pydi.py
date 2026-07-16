import pytest
from pydi_core import (
    PyDI,
    ServiceFactory,
    CircularDependencyError,
    AlreadyFinalizedError,
    InvalidLifetimeError,
    UnknownDependencyError,
)


def test_singleton_lifetime():
    """Test that singleton services return the same instance."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.finalize()
    a1 = pydi.get_service(ServiceA)
    a2 = pydi.get_service(ServiceA)
    assert a1 is a2


def test_transient_lifetime():
    """Test that transient services return different instances."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()
    a1 = pydi.get_service(ServiceA)
    a2 = pydi.get_service(ServiceA)
    assert a1 is not a2


def test_scoped_lifetime():
    """Test that scoped services return different instances per scope."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SCOPED)
    pydi.finalize()
    a1 = pydi.get_service(ServiceA)
    a2 = pydi.get_service(ServiceA)
    assert a1 is not a2


def test_dependency_injection():
    """Test that dependencies are correctly injected."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self, service_a: ServiceA):
            self.service_a = service_a

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceB, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()
    b = pydi.get_service(ServiceB)
    assert isinstance(b.service_a, ServiceA)


def test_factory_injection():
    """Test that service factories work correctly."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self, service_a_factory: ServiceFactory[ServiceA]):
            self.a1 = service_a_factory.create_instance()
            self.a2 = service_a_factory.create_instance()

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_TRANSIENT)
    pydi.register_service(ServiceB, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()
    b = pydi.get_service(ServiceB)
    assert isinstance(b.a1, ServiceA)
    assert isinstance(b.a2, ServiceA)
    assert b.a1 is not b.a2


def test_circular_dependency_error():
    """Test that circular dependencies are detected.

    This test verifies circular dependency detection using a three-service
    circular chain: A -> B -> C -> A
    """
    class ServiceA:
        def __init__(self, service_c):
            pass

    class ServiceB:
        def __init__(self, service_a: ServiceA):
            pass

    class ServiceC:
        def __init__(self, service_b: ServiceB):
            pass

    # Update ServiceA annotation to reference ServiceC
    ServiceA.__init__.__annotations__['service_c'] = ServiceC

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceB, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceC, PyDI.LIFETIME_SINGLETON)
    with pytest.raises(CircularDependencyError):
        pydi.finalize()


def test_already_finalized_error():
    """Test that registering after finalization raises error."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.finalize()
    with pytest.raises(AlreadyFinalizedError):
        pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)


def test_invalid_lifetime_error():
    """Test that invalid lifetime values raise error."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    with pytest.raises(InvalidLifetimeError):
        pydi.register_service(ServiceA, 999)


def test_unknown_dependency_error():
    """Test that missing type annotations raise error."""
    class ServiceA:
        def __init__(self, missing):
            pass

    pydi = PyDI()
    with pytest.raises(UnknownDependencyError):
        pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)


def test_unknown_service_error():
    """Test that requesting unregistered service raises error."""
    pydi = PyDI()
    with pytest.raises(UnknownDependencyError):
        pydi.get_service(type('Unknown', (), {}))


def test_multiple_dependencies():
    """Test service with multiple dependencies."""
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
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceB, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceC, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()
    c = pydi.get_service(ServiceC)
    assert isinstance(c.service_a, ServiceA)
    assert isinstance(c.service_b, ServiceB)


def test_scoped_lifetime_within_same_resolution():
    """Test that scoped services reuse instance within same resolution."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self, service_a: ServiceA):
            self.service_a = service_a

    class ServiceC:
        def __init__(self, service_a: ServiceA, service_b: ServiceB):
            self.service_a = service_a
            self.service_b = service_b

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SCOPED)
    pydi.register_service(ServiceB, PyDI.LIFETIME_TRANSIENT)
    pydi.register_service(ServiceC, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()
    c = pydi.get_service(ServiceC)
    # Within same resolution, ServiceA should be the same instance
    assert c.service_a is c.service_b.service_a


def test_factory_respects_lifetime():
    """Test that factory-created instances respect service lifetime."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self, factory: ServiceFactory[ServiceA]):
            self.factory = factory

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceB, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()
    b = pydi.get_service(ServiceB)
    a1 = b.factory.create_instance()
    a2 = b.factory.create_instance()
    # Singleton should return same instance
    assert a1 is a2


def test_auto_finalize_on_get_service():
    """Test that get_service automatically finalizes if not done."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    # Don't call finalize explicitly
    a = pydi.get_service(ServiceA)
    assert isinstance(a, ServiceA)
    assert pydi.finalized


def test_missing_dependency():
    """Test that missing dependencies are detected during finalization."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self, service_a: ServiceA):
            self.service_a = service_a

    pydi = PyDI()
    # Register ServiceB without ServiceA
    pydi.register_service(ServiceB, PyDI.LIFETIME_TRANSIENT)
    with pytest.raises(UnknownDependencyError):
        pydi.finalize()


def test_invalid_lifetime_type():
    """Test that non-integer lifetime values raise error."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    with pytest.raises(InvalidLifetimeError):
        pydi.register_service(ServiceA, "singleton")  # type: ignore


def test_deep_dependency_chain():
    """Test that deep dependency chains work correctly."""
    class ServiceA:
        def __init__(self):
            pass

    class ServiceB:
        def __init__(self, service_a: ServiceA):
            self.service_a = service_a

    class ServiceC:
        def __init__(self, service_b: ServiceB):
            self.service_b = service_b

    class ServiceD:
        def __init__(self, service_c: ServiceC):
            self.service_c = service_c

    pydi = PyDI()
    pydi.register_service(ServiceA, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceB, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceC, PyDI.LIFETIME_SINGLETON)
    pydi.register_service(ServiceD, PyDI.LIFETIME_TRANSIENT)
    pydi.finalize()
    d = pydi.get_service(ServiceD)
    assert isinstance(d.service_c.service_b.service_a, ServiceA)


def test_internal_get_factory_for_unregistered_service():
    """Test that __get_factory raises error for unregistered service."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.finalize()

    # Access internal method to test the defensive check
    with pytest.raises(UnknownDependencyError):
        pydi._PyDI__get_factory(ServiceA)  # type: ignore


def test_internal_instantiate_unregistered_service():
    """Test __instantiate_service raises error for unregistered service."""
    class ServiceA:
        def __init__(self):
            pass

    pydi = PyDI()
    pydi.finalize()

    # Access internal method to test the defensive check
    with pytest.raises(UnknownDependencyError):
        pydi._PyDI__instantiate_service(ServiceA)  # type: ignore

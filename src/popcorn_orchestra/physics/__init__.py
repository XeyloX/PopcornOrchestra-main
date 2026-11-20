"""Public entry points for the popcorn physics model."""

from .kernel import KernelParameters, KernelState, create_kernel
from .population import KernelInstance, generate_kernels

__all__ = [
    "KernelInstance",
    "KernelParameters",
    "KernelState",
    "create_kernel",
    "generate_kernels",
]


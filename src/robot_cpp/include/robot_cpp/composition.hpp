#pragma once

#include "robot_cpp/application.hpp"

namespace robot_cpp {

// Construct and assemble the application's dependencies.
[[nodiscard]] Application compose();

}  // namespace robot_cpp

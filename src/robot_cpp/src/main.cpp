#include <exception>
#include <iostream>
#include <rclcpp/rclcpp.hpp>

#include "robot_cpp/composition.hpp"

int main(int argc, char* argv[]) {
    rclcpp::init(argc, argv);

    int exit_code = 0;

    try {
        auto application = robot_cpp::compose();
        application.run();
    } catch (const std::exception& error) {
        std::cerr << "Application failure: " << error.what() << '\n';

        exit_code = 1;
    }

    rclcpp::shutdown();

    return exit_code;
}

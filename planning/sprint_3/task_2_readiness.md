# Task 2 Readiness - DESD Group 35

## Overview

Task 1 established the strategic and operational foundations for our local producer marketplace. The documentation and modelling developed throughout all 3 sprints helps to support our chosen architecture and our implementation and integration of the wider application in Task 2.

## Product Listing
- Executable BPMN processes deployed within Camunda 8 SaaS, can be used for further deployment.
- Camunda Forms implemented for product submission and manual certification review.
- Ten Python job workers implemented to automate business processes, simulates the business model.
- Product information validation and organic certification verification implemented.
- MongoDB Atlas integrated for persistent product storage and audit logging for our future database use.
- Successful end to end execution demonstrated for organic and non organic listings of products.

## Inventory Management
- Operational BPMN modelling provides the foundation for inventory automation.
- Inventory management will support stock monitoring and quantity updates for the business.
- Integration with product listing and the BPMN models together will maintain consistency across functionalities.
- Completion and verification of the inventory implementation remains a high business priority.

## Reusable elements and models for architecture
- Executable BPMN models and Camunda Forms.
- Python business logic, service tasks and database repositories.
- MongoDB collections and product data structures.
- Requirements, traceability documentation and deployment instructions will be looked back upon throughout development.
- Product backlog to be used throughout task 2.

## Task 2 integration process
- Connect the operational processes to the wider marketplace application.
- Develop the app interfaces for producers and other relevant stakeholders based off models.
- Establish consistent data structures across product listing and inventory management.
- Introduce appropriate authentication and RBAC. (Role based access controll)

## Current Limitations (To be improved upon)
- Replace simulated certification services with external integrations where appropriate, such as the organic certification.
- Extend automated testing and verify remaining exception scenarios, test the boundaries further.

## Conclusion

Task 1 provides us with a reusable technical foundation that fully supports Task 2s greater implementation. With this foundation, further testing, application development and integration will help us deliver the complete marketplace solution entirely due to our foundation.
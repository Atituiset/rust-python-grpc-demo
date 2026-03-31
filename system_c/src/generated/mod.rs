mod data_pb2 {
    include!("data.rs");
}

pub use data_pb2::{DataItem, DataResponse, Empty, DataServiceClient};
